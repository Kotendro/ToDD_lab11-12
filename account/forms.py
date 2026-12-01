__all__ = [
    "LoginForm",
    "SignUpForm",
    "normalize_phone",
]

import re

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.db import transaction

from main.common.input_rules import apply_input_rule
from main.models import Client

PHONE_PATTERN = re.compile(r"^\+?[\d\s()-]+$")


def normalize_phone(value):
    """Номер телефона без пробелов, скобок и дефисов: +7 (999) 123-45-67 -> +79991234567."""
    value = value.strip()
    digits = re.sub(r"\D", "", value)
    return f"+{digits}" if value.startswith("+") else digits


class LoginForm(AuthenticationForm):
    """
    Вход по логину. Если вместо логина введён номер телефона,
    он приводится к виду, в котором сохраняется при регистрации.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Логин или номер телефона"

    def clean_username(self):
        username = self.cleaned_data["username"]
        if PHONE_PATTERN.match(username) and re.search(r"\d", username):
            return normalize_phone(username)
        return username


class SignUpForm(UserCreationForm):
    """
    Регистрация клиента по номеру телефона.

    Номер телефона становится логином пользователя и связывает его
    с клиентом: если клиент с таким номером уже есть, пользователь
    привязывается к нему (без проверок, на доверии), иначе клиент
    создаётся из ФИО формы.
    """

    phone_number = forms.CharField(label="Номер телефона", max_length=25)
    last_name = forms.CharField(label="Фамилия", max_length=60, required=False)
    first_name = forms.CharField(label="Имя", max_length=60, required=False)
    middle_name = forms.CharField(label="Отчество", max_length=60, required=False)

    field_order = [
        "phone_number",
        "last_name",
        "first_name",
        "middle_name",
        "password1",
        "password2",
    ]

    class Meta(UserCreationForm.Meta):
        fields = ()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("phone_number", "last_name", "first_name", "middle_name"):
            apply_input_rule(self.fields[name], Client._meta.get_field(name))

        self.fields["last_name"].help_text = (
            "Можно не заполнять, если вы уже клиент курорта."
        )
        self.client = None

    def clean_phone_number(self):
        phone_number = normalize_phone(self.cleaned_data["phone_number"])

        if self._meta.model.objects.filter(username=phone_number).exists():
            raise forms.ValidationError(
                "Пользователь с таким номером телефона уже зарегистрирован."
            )

        self.client = Client.objects.filter(phone_number=phone_number).first()
        if self.client is not None and self.client.user_id is not None:
            raise forms.ValidationError(
                "Этот номер телефона уже привязан к другому аккаунту."
            )

        return phone_number

    def clean(self):
        cleaned_data = super().clean()
        if self.client is None and "phone_number" in cleaned_data:
            for name in ("last_name", "first_name"):
                if not cleaned_data.get(name):
                    self.add_error(
                        name,
                        "Клиент с таким номером не найден - заполните ФИО.",
                    )
        return cleaned_data

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data["phone_number"]
        user.save()

        client = self.client or Client(
            phone_number=user.username,
            last_name=self.cleaned_data["last_name"],
            first_name=self.cleaned_data["first_name"],
            middle_name=self.cleaned_data["middle_name"] or None,
        )
        client.user = user
        client.save()
        return user
