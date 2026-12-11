from decimal import Decimal, InvalidOperation

from aiogram import F, Router
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove
from sqlalchemy.ext.asyncio import AsyncSession

from constants import choice_statistic, choice_type
from keyboards import (
    category_keyboard_expenses,
    category_keyboard_income,
    category_transaction_keyboard,
    change_history_category_keyboard,
    create_category_type_keyboard,
    del_category_keyboard,
    edit_category_keyboard,
    edit_history_keyboard,
    history_keyboard,
    limits_for_category_keyboard,
    limits_keyboard,
    main_keyboard,
    statistic_keyboard,
)
from services import (
    add_transaction,
    create_category,
    delete_category,
    delete_transaction,
    ensure_user_exists,
    format_response,
    get_balance,
    get_category_month_expenses,
    get_day_expenses,
    get_expenses_by_category,
    get_last_transactions,
    get_limits_status,
    get_month_expenses,
    get_transaction_by_id,
    get_user_categories,
    set_limit_category,
    set_limit_month,
    update_category_name,
    update_transaction_amount,
    update_transaction_category,
)
from states import (
    StateCreateCategory,
    StateDelTransaction,
    StateEditCategory,
    StateEditTransaction,
    StateExpensesRevenue,
    StateSetAmount,
    StateSetAmountCategory,
    StateStatistic,
)

router = Router()

ADD_TYPE_MAP = {
    'new_cat_income': 'income',
    'new_cat_expenses': 'expenses',
}


def parse_positive_amount(raw_text: str | None) -> Decimal | None:
    if raw_text is None:
        return None
    cleaned = raw_text.strip().replace(',', '.')
    try:
        value = Decimal(cleaned)
    except InvalidOperation:
        return None
    if not value.is_finite() or value <= 0:
        return None
    return value.quantize(Decimal('0.01'))


async def build_limits_text(session: AsyncSession, user_id: int) -> str:
    monthly_limit, expenses, limited_cats = await get_limits_status(
        session,
        user_id,
    )
    if monthly_limit is not None:
        balance = monthly_limit - expenses
        limit_str = f'{monthly_limit}'
        balance_str = f'{balance}'
    else:
        limit_str = 'Не установлен'
        balance_str = '—'

    lines = [
        '💰 Общий бюджет на месяц:',
        f'Лимит: {limit_str}',
        f'Потрачено: {expenses}',
        f'Остаток: {balance_str}',
        '',
        '📊 Лимиты по категориям:',
    ]
    if not limited_cats:
        lines.append('Лимиты по категориям не заданы')
    else:
        for cat in limited_cats:
            lines.append(f'{cat.name}: {cat.limit_amount}')
    return '\n'.join(lines)


@router.message(Command('menu'))
@router.message(CommandStart())
async def cmd_start(
    message: Message,
    state: FSMContext,
    session: AsyncSession,
) -> None:
    await ensure_user_exists(session, message.from_user.id)
    await state.clear()
    await message.answer(text='Выберите действие:', reply_markup=main_keyboard())


@router.message(Command('cancel'))
@router.message(F.text == 'Отмена')
async def cancel_handler(message: Message, state: FSMContext) -> None:
    current_state = await state.get_state()
    if current_state is None:
        await message.answer('Отменять нечего.', reply_markup=main_keyboard())
        return
    await state.clear()
    await message.answer('Текущий процесс отменен.', reply_markup=main_keyboard())


@router.message(F.text == 'Добавить транзакцию💰', StateFilter(None))
async def add_transaction_start(message: Message, state: FSMContext) -> None:
    await state.set_state(StateExpensesRevenue.amount_money)
    await message.answer('Введите сумму:', reply_markup=ReplyKeyboardRemove())


@router.message(F.text == 'Статистика транзакций📊', StateFilter(None))
async def transaction_statistics(message: Message, state: FSMContext) -> None:
    await state.set_state(StateStatistic.statistics)
    await message.answer(
        'Открываем раздел статистики...',
        reply_markup=ReplyKeyboardRemove(),
    )
    await message.answer(
        'Выбери что хочешь посмотреть:',
        reply_markup=statistic_keyboard(),
    )


@router.callback_query(StateStatistic.statistics, F.data.startswith('statistic:'))
async def process_statistics(
    callback: CallbackQuery,
    session: AsyncSession,
) -> None:
    await callback.answer()
    user_id = callback.from_user.id
    key = callback.data.split(':', 1)[1]
    if choice_statistic.get(key) is None:
        await callback.message.answer('Не найдено!')
        return

    if key == 'one_day':
        total = await get_day_expenses(session, user_id)
        await callback.message.answer(f'Расходы за день:\n{total}')
    elif key == 'one_month':
        total = await get_month_expenses(session, user_id)
        await callback.message.answer(f'Расходы за месяц:\n{total}')
    elif key == 'budget_balance':
        balance = await get_balance(session, user_id)
        await callback.message.answer(f'Баланс за все время:\n{balance}')
    elif key == 'status_limit':
        msg_text = await build_limits_text(session, user_id)
        await callback.message.answer(msg_text)
    elif key == 'expenses_by_category':
        rows = await get_expenses_by_category(session, user_id)
        if not rows:
            await callback.message.answer('Расходов пока нет')
            return
        lines = ['Расходы по категориям:']
        lines.extend(f'{category}: {amount}' for category, amount in rows)
        await callback.message.answer('\n'.join(lines))


@router.message(StateExpensesRevenue.amount_money)
async def choice_type_transaction(message: Message, state: FSMContext) -> None:
    amount = parse_positive_amount(message.text)
    if amount is None:
        await message.answer('Введите корректное положительное число')
        return
    await state.update_data(amount_money=str(amount))
    await state.set_state(StateExpensesRevenue.transaction_type)
    await message.answer(
        'Выберите тип транзакции:',
        reply_markup=category_transaction_keyboard(),
    )


@router.callback_query(
    StateExpensesRevenue.transaction_type,
    F.data.startswith('type:'),
)
async def process_transaction_choice_type(
    callback: CallbackQuery,
    state: FSMContext,
    session: AsyncSession,
) -> None:
    await callback.answer()
    key = callback.data.split(':', 1)[1]
    if choice_type.get(key) is None:
        await callback.message.answer('Не найдено!')
        return

    user_id = callback.from_user.id
    await ensure_user_exists(session, user_id)
    categories = await get_user_categories(
        session,
        user_id,
        transaction_type=key,
    )
    await state.update_data(transaction_type=key)
    await state.set_state(StateExpensesRevenue.category)

    if key == 'income':
        kb = category_keyboard_income(categories)
    else:
        kb = category_keyboard_expenses(categories)
    await callback.message.answer('Выберите категорию:', reply_markup=kb)


@router.callback_query(
    StateExpensesRevenue.category,
    F.data.startswith('income_cat:'),
)
async def process_income_category(
    callback: CallbackQuery,
    state: FSMContext,
    session: AsyncSession,
) -> None:
    await callback.answer()
    category_id = int(callback.data.split(':', 1)[1])
    data = await state.get_data()
    amount = Decimal(data['amount_money'])

    tx = await add_transaction(
        session=session,
        user_id=callback.from_user.id,
        category_id=category_id,
        transaction_type='income',
        amount=amount,
    )
    if tx is None:
        await callback.message.answer('Категория не найдена!')
        return

    await state.clear()
    await callback.message.answer(
        'Добавлен доход:\n' + format_response(tx),
        reply_markup=main_keyboard(),
    )


@router.callback_query(
    StateExpensesRevenue.category,
    F.data.startswith('expenses_cat:'),
)
async def process_expenses_category(
    callback: CallbackQuery,
    state: FSMContext,
    session: AsyncSession,
) -> None:
    await callback.answer()
    user_id = callback.from_user.id
    category_id = int(callback.data.split(':', 1)[1])
    data = await state.get_data()
    amount = Decimal(data['amount_money'])

    tx = await add_transaction(
        session=session,
        user_id=user_id,
        category_id=category_id,
        transaction_type='expenses',
        amount=amount,
    )
    if tx is None:
        await callback.message.answer('Категория не найдена!')
        return

    if tx.category and tx.category.limit_amount is not None:
        spent = await get_category_month_expenses(session, user_id, category_id)
        if spent > tx.category.limit_amount:
            await callback.message.answer(
                'Расходы превышают лимит по категории⚠️‼️'
            )

    await state.clear()
    await callback.message.answer(
        'Добавлен расход:\n' + format_response(tx),
        reply_markup=main_keyboard(),
    )


@router.message(F.text == 'История🕒')
async def get_history(message: Message, session: AsyncSession) -> None:
    last_transactions = await get_last_transactions(
        session,
        message.from_user.id,
        limit=5,
    )
    if not last_transactions:
        await message.answer('У вас пока нет истории операций')
        return

    lines = ['Ваши последние операции:']
    for tx in last_transactions:
        cat_name = tx.category.name if tx.category else 'Без категории'
        type_title = choice_type.get(tx.transaction_type, tx.transaction_type)
        lines.append(f'№{tx.id} {type_title}: {cat_name} - {tx.amount}')
    await message.answer('\n'.join(lines), reply_markup=history_keyboard())


@router.callback_query(F.data == 'history_del_edit:del_transactions')
async def process_delete_transactions(
    callback: CallbackQuery,
    state: FSMContext,
) -> None:
    await callback.answer()
    await state.set_state(StateDelTransaction.number)
    await callback.message.answer(
        'Введите id транзакции которую хотите удалить:'
    )


@router.message(StateDelTransaction.number, F.text)
async def del_transaction_handler(
    message: Message,
    state: FSMContext,
    session: AsyncSession,
) -> None:
    if not message.text.isdigit():
        await message.answer('Вводите только цифры!')
        return

    deleted = await delete_transaction(
        session,
        message.from_user.id,
        int(message.text),
    )
    if not deleted:
        await message.answer('Транзакция с таким номером не найдена.')
        return

    await message.answer('Транзакция успешно удалена ✅')
    await state.clear()


@router.callback_query(F.data == 'history_del_edit:edit_transactions')
async def process_edit_transactions(
    callback: CallbackQuery,
    state: FSMContext,
) -> None:
    await callback.answer()
    await state.set_state(StateEditTransaction.number)
    await callback.message.answer(
        'Введите id транзакции которую хотите изменить:'
    )


@router.message(StateEditTransaction.number, F.text)
async def edit_id(
    message: Message,
    state: FSMContext,
    session: AsyncSession,
) -> None:
    if not message.text.isdigit():
        await message.answer('Вводите только цифры!')
        return

    tx = await get_transaction_by_id(
        session,
        message.from_user.id,
        int(message.text),
    )
    if tx is None:
        await message.answer('Транзакция с таким номером не найдена.')
        return

    await state.update_data(edit_id=tx.id)
    await message.answer(
        'Транзакция найдена ✅\nВыберите что хотите изменить:\n',
        reply_markup=edit_history_keyboard(),
    )


@router.callback_query(F.data == 'edit_history:amount')
async def edit_amount(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.set_state(StateEditTransaction.new_amount)
    await callback.message.answer('Введите новую сумму:')


@router.message(StateEditTransaction.new_amount, F.text)
async def save_edit_amount(
    message: Message,
    state: FSMContext,
    session: AsyncSession,
) -> None:
    amount = parse_positive_amount(message.text)
    if amount is None:
        await message.answer('Введите корректное положительное число!')
        return

    data = await state.get_data()
    updated = await update_transaction_amount(
        session,
        message.from_user.id,
        data['edit_id'],
        amount,
    )
    if not updated:
        await message.answer('Транзакция с таким номером не найдена.')
        return

    await state.set_state(StateEditTransaction.number)
    await message.answer(
        'Сумма успешно изменена✅\nХотите изменить что-то еще?\n',
        reply_markup=edit_history_keyboard(),
    )


@router.callback_query(F.data == 'edit_history:category')
async def edit_category(
    callback: CallbackQuery,
    state: FSMContext,
    session: AsyncSession,
) -> None:
    await callback.answer()
    categories = await get_user_categories(session, callback.from_user.id)
    await state.set_state(StateEditTransaction.new_category)
    await callback.message.answer(
        'Выберите новую категорию:',
        reply_markup=change_history_category_keyboard(categories),
    )


@router.callback_query(
    StateEditTransaction.new_category,
    F.data.startswith('edit_history_cat:'),
)
async def save_edit_category(
    callback: CallbackQuery,
    state: FSMContext,
    session: AsyncSession,
) -> None:
    await callback.answer()
    data = await state.get_data()
    new_category_id = int(callback.data.split(':', 1)[1])

    updated = await update_transaction_category(
        session,
        callback.from_user.id,
        data['edit_id'],
        new_category_id,
    )
    if not updated:
        await callback.message.answer('Транзакция или категория не найдена.')
        return

    await state.set_state(StateEditTransaction.number)
    await callback.message.answer(
        'Категория успешно изменена✅\nХотите изменить что-то еще?\n',
        reply_markup=edit_history_keyboard(),
    )


@router.callback_query(F.data == 'edit_history:end_edit')
async def end_edit(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await callback.message.answer('Редактирование завершено!✅')
    await state.clear()


@router.message(F.text == 'Информация по доступным командамℹ️')
async def get_info(message: Message) -> None:
    await message.answer(
        'Доступные команды:\n'
        '/menu - Открыть главное меню\n'
        '/cancel - Отменить/Прервать действие'
    )


@router.message(F.text == 'Настройки⚙️')
async def choice_settings(message: Message) -> None:
    await message.answer('Список настроек:\n', reply_markup=limits_keyboard())


@router.callback_query(F.data == 'limits:set_limit_month')
async def process_set_limit_for_month(
    callback: CallbackQuery,
    state: FSMContext,
) -> None:
    await callback.answer()
    await state.set_state(StateSetAmount.amount)
    await callback.message.answer('Установите лимит:')


@router.message(StateSetAmount.amount)
async def set_limit_for_month(
    message: Message,
    state: FSMContext,
    session: AsyncSession,
) -> None:
    amount = parse_positive_amount(message.text)
    if amount is None:
        await message.answer('Введите корректное положительное число!')
        return

    await set_limit_month(session, message.from_user.id, amount)
    await message.answer(f'Лимит на месяц установлен {amount}')
    await state.clear()


@router.callback_query(F.data == 'limits:set_limit_category')
async def process_set_limit_for_category(
    callback: CallbackQuery,
    state: FSMContext,
    session: AsyncSession,
) -> None:
    await callback.answer()
    user_id = callback.from_user.id
    await ensure_user_exists(session, user_id)
    categories = await get_user_categories(
        session,
        user_id,
        transaction_type='expenses',
    )
    await state.set_state(StateSetAmountCategory.category)
    await callback.message.answer(
        'Выберите категорию для установки лимита:\n',
        reply_markup=limits_for_category_keyboard(categories),
    )


@router.callback_query(
    StateSetAmountCategory.category,
    F.data.startswith('limits_category:'),
)
async def process_set_limit_amount(
    callback: CallbackQuery,
    state: FSMContext,
) -> None:
    await callback.answer()
    category_id = int(callback.data.split(':', 1)[1])
    await state.set_state(StateSetAmountCategory.amount)
    await state.update_data(category_id=category_id)
    await callback.message.answer('Введите сумму лимита:')


@router.message(StateSetAmountCategory.amount, F.text)
async def set_amount_limit_category(
    message: Message,
    state: FSMContext,
    session: AsyncSession,
) -> None:
    amount = parse_positive_amount(message.text)
    if amount is None:
        await message.answer('Введите корректное положительное число!')
        return

    data = await state.get_data()
    category = await set_limit_category(
        session,
        message.from_user.id,
        data['category_id'],
        amount,
    )
    if category is None:
        await message.answer('Категория не найдена.')
        await state.clear()
        return

    await message.answer(
        f'Лимит на категорию {category.name} установлен в размере {amount}'
    )
    await state.clear()


@router.callback_query(F.data == 'limits:add_category')
async def process_add_type_cat(
    callback: CallbackQuery,
    state: FSMContext,
) -> None:
    await callback.answer()
    await state.set_state(StateCreateCategory.type_category)
    await callback.message.answer(
        'Выберите тип транзакции:\n',
        reply_markup=create_category_type_keyboard(),
    )


@router.callback_query(
    StateCreateCategory.type_category,
    F.data.startswith('add_type:'),
)
async def process_add_name_cat(
    callback: CallbackQuery,
    state: FSMContext,
) -> None:
    await callback.answer()
    raw_key = callback.data.split(':', 1)[1]
    tx_type = ADD_TYPE_MAP.get(raw_key)
    if tx_type is None:
        await callback.message.answer('Неизвестный тип категории!')
        return

    await state.update_data(type_category=tx_type)
    await state.set_state(StateCreateCategory.name)
    await callback.message.answer(
        'Введите название категории с эмодзи или без как желаете🤗'
    )


@router.message(StateCreateCategory.name, F.text)
async def add_name_category(
    message: Message,
    state: FSMContext,
    session: AsyncSession,
) -> None:
    user_id = message.from_user.id
    await ensure_user_exists(session, user_id)
    data = await state.get_data()
    category = await create_category(
        session,
        user_id=user_id,
        transaction_type=data['type_category'],
        name=message.text.strip(),
    )
    if category is None:
        await message.answer('Категория с таким названием уже существует!')
        return

    await message.answer(f'Категория успешно добавлена {category.name}! ✅')
    await state.clear()


@router.callback_query(F.data == 'limits:delete_category')
async def select_del_category(
    callback: CallbackQuery,
    session: AsyncSession,
) -> None:
    await callback.answer()
    categories = await get_user_categories(session, callback.from_user.id)
    await callback.message.answer(
        'Выберите категорию которую хотите удалить.',
        reply_markup=del_category_keyboard(categories),
    )


@router.callback_query(F.data.startswith('del_cat:'))
async def del_category_handler(
    callback: CallbackQuery,
    session: AsyncSession,
) -> None:
    await callback.answer()
    category_id = int(callback.data.split(':', 1)[1])
    deleted_name = await delete_category(
        session,
        callback.from_user.id,
        category_id,
    )
    if deleted_name is None:
        await callback.message.answer('Категория уже удалена или не найдена.')
        return
    await callback.message.answer(f'Категория успешно удалена: {deleted_name}')


@router.callback_query(F.data == 'limits:edit_category')
async def select_edit_category(
    callback: CallbackQuery,
    session: AsyncSession,
) -> None:
    await callback.answer()
    categories = await get_user_categories(session, callback.from_user.id)
    await callback.message.answer(
        'Выберите категорию которую хотите редактировать:',
        reply_markup=edit_category_keyboard(categories),
    )


@router.callback_query(F.data.startswith('edit_cat:'))
async def edit_category_start(
    callback: CallbackQuery,
    state: FSMContext,
) -> None:
    await callback.answer()
    category_id = int(callback.data.split(':', 1)[1])
    await state.update_data(edit_category_id=category_id)
    await state.set_state(StateEditCategory.name)
    await callback.message.answer('Введите новое название для категории:')


@router.message(StateEditCategory.name, F.text)
async def save_edit_name(
    message: Message,
    state: FSMContext,
    session: AsyncSession,
) -> None:
    new_name = message.text.strip()
    data = await state.get_data()
    updated = await update_category_name(
        session,
        message.from_user.id,
        data['edit_category_id'],
        new_name,
    )
    if not updated:
        await message.answer(
            'Не удалось изменить: категория не найдена или имя уже занято.'
        )
        return

    await message.answer(f'Название категории успешно изменено {new_name}! ✅')
    await state.clear()


@router.message(StateExpensesRevenue.amount_money, F.text)
@router.message(StateCreateCategory.type_category, F.text)
@router.message(StateSetAmountCategory.category, F.text)
@router.message(StateStatistic.statistics, F.text)
@router.message(StateExpensesRevenue.transaction_type, F.text)
@router.message(StateExpensesRevenue.category, F.text)
async def ignore_text_product(message: Message) -> None:
    await message.answer('Пожалуйста, сделай выбор и нажми на кнопку.')


@router.message(StateFilter(None), F.text)
async def other(message: Message) -> None:
    await message.answer('Нажми /start чтобы открыть главное меню.')
