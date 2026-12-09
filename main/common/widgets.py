__all__ = [
    "RelatedPickerWidget",
]

from django import forms

from main.common.form_drafts import PICK_PARAM


class RelatedPickerWidget(forms.Widget):
    """
    Выбор связанной записи через страницу списка вместо огромного select.

    Рисует скрытое поле со значением (pk), поле только для чтения с названием
    выбранной записи и кнопку "Выбрать...". Кнопка отправляет форму с
    параметром pick=<имя поля> - вьюха сохраняет введённое в черновик
    и переводит на список связанной модели (main/views/common/base.py).
    """

    template_name = "main/widgets/related_picker.html"

    def __init__(self, model, attrs=None):
        super().__init__(attrs)
        self.model = model

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        selected = None
        if value not in (None, ""):
            selected = self.model._default_manager.filter(pk=value).first()

        context["widget"]["display"] = str(selected) if selected else ""
        context["widget"]["pick_param"] = PICK_PARAM
        return context
