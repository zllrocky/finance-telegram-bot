from collections.abc import Sequence

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from constants import (
    choice_add_type,
    choice_del_or_edit,
    choice_edit,
    choice_limits,
    choice_statistic,
    choice_type,
)
from models import Category


def main_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text='Добавить транзакцию💰'),
                KeyboardButton(text='Статистика транзакций📊'),
            ],
            [
                KeyboardButton(text='История🕒'),
                KeyboardButton(text='Настройки⚙️'),
            ],
            [KeyboardButton(text='Информация по доступным командамℹ️')],
        ],
        resize_keyboard=True,
    )


def category_transaction_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=title, callback_data=f'type:{key}')]
            for key, title in choice_type.items()
        ]
    )


def category_keyboard_income(
    categories: Sequence[Category],
) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=cat.name,
                    callback_data=f'income_cat:{cat.id}',
                )
            ]
            for cat in categories
        ]
    )


def category_keyboard_expenses(
    categories: Sequence[Category],
) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=cat.name,
                    callback_data=f'expenses_cat:{cat.id}',
                )
            ]
            for cat in categories
        ]
    )


def statistic_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=title, callback_data=f'statistic:{key}')]
            for key, title in choice_statistic.items()
        ]
    )


def limits_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=title, callback_data=f'limits:{key}')]
            for key, title in choice_limits.items()
        ]
    )


def limits_for_category_keyboard(
    categories: Sequence[Category],
) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=cat.name,
                    callback_data=f'limits_category:{cat.id}',
                )
            ]
            for cat in categories
        ]
    )


def create_category_type_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=title, callback_data=f'add_type:{key}')]
            for key, title in choice_add_type.items()
        ]
    )


def del_category_keyboard(
    categories: Sequence[Category],
) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=cat.name,
                    callback_data=f'del_cat:{cat.id}',
                )
            ]
            for cat in categories
        ]
    )


def edit_category_keyboard(
    categories: Sequence[Category],
) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=cat.name,
                    callback_data=f'edit_cat:{cat.id}',
                )
            ]
            for cat in categories
        ]
    )


def history_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=title,
                    callback_data=f'history_del_edit:{key}',
                )
            ]
            for key, title in choice_del_or_edit.items()
        ]
    )


def edit_history_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=title, callback_data=f'edit_history:{key}')]
            for key, title in choice_edit.items()
        ]
    )


def change_history_category_keyboard(
    categories: Sequence[Category],
) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=cat.name,
                    callback_data=f'edit_history_cat:{cat.id}',
                )
            ]
            for cat in categories
        ]
    )
