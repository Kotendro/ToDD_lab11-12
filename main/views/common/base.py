__all__ = [
    "BaseModelListView",
    "BaseModelCreateView",
    "BaseModelUpdateView",
    "BaseModelDeleteView",
]

from urllib.parse import urlencode

from django.contrib import messages
from django.db import models
from django.db.models import ProtectedError, RestrictedError
from django.forms import ModelChoiceField
from django.shortcuts import redirect
from django.urls import NoReverseMatch, reverse
from django.views.generic import (
    CreateView,
    DeleteView,
    ListView,
    UpdateView,
)

from main.common.filters import ModelFilterForm
from main.common.form_drafts import (
    DRAFT_PARAM,
    PICK_PARAM,
    PICKED_PARAM,
    add_query,
    get_draft,
    pop_draft,
    save_draft,
)
from main.common.widgets import RelatedPickerWidget
from main.common.input_rules import apply_input_rule
from main.common.ownership import filter_owned, get_user_client, has_owner_access

from .mixins import ModelPermissionMixin, ReturnUrlMixin


class BaseModelListView(ModelPermissionMixin, ListView):
    """
    Вьюха - Общий шаблон для странички list.
    Поддерживает сортировку, фильтрацию, пагинацию
    и кнопку "создать на основании".
    """

    template_name = "main/common/list.html"
    context_object_name = "rows"
    paginate_by = 15
    fields = None
    return_url_param = ReturnUrlMixin.return_url_param
    perm_action = "view"

    def get_fields(self):
        if self.fields == "__all__":
            return [f for f in self.model._meta.fields if not f.primary_key]
        if self.fields is not None:
            return [self.model._meta.get_field(name) for name in self.fields]
        return []

    def get_sortable_fields(self):
        return self.get_fields()

    def get_filterable_fields(self):
        return self.get_fields()

    def get_owner_client(self):
        """Клиент, которым ограничен список, если у пользователя доступ только к своим данным."""
        if has_owner_access(self.request.user, self.model):
            return get_user_client(self.request.user)
        return None

    def get_filter_form(self):
        """Форма фильтров по текущим GET-параметрам (создаётся один раз)."""
        if not hasattr(self, "_filter_form"):
            self._filter_form = ModelFilterForm(
                self.request.GET,
                model_fields=self.get_filterable_fields(),
                owner_client=self.get_owner_client(),
            )
        return self._filter_form

    def apply_filters(self, queryset):
        """Применить фильтры к queryset."""
        return queryset.filter(**self.get_filter_form().get_filters())

    def apply_sorting(self, queryset):
        """Применить сортировку к queryset."""
        sort_by = self.request.GET.get("sort_by")
        sort_order = self.request.GET.get("sort_order", "asc")

        if sort_by:
            sortable_field_names = [f.name for f in self.get_sortable_fields()]

            if sort_by in sortable_field_names:
                if sort_order == "desc":
                    return queryset.order_by(f"-{sort_by}", "-pk")
                return queryset.order_by(sort_by, "-pk")

        return queryset.order_by("-pk")

    def get_queryset(self):
        queryset = super().get_queryset()
        owner_client = self.get_owner_client()
        if owner_client is not None:
            queryset = filter_owned(queryset, owner_client)
        queryset = self.apply_filters(queryset)
        return self.apply_sorting(queryset)

    def get_valid_page_url(self):
        """
        Если page из query больше не существует,
        вернуть адрес ближайшей валидной страницы с теми же query.
        """
        page = self.request.GET.get(self.page_kwarg)
        if page is None:
            return None

        queryset = self.get_queryset()
        paginator = self.get_paginator(
            queryset,
            self.get_paginate_by(queryset),
            orphans=self.get_paginate_orphans(),
            allow_empty_first_page=self.get_allow_empty(),
        )

        try:
            number = int(page)
        except ValueError:
            number = paginator.num_pages if page == "last" else 1

        valid_number = min(max(number, 1), paginator.num_pages)
        if str(valid_number) == page:
            return None

        query = self.request.GET.copy()
        if valid_number == 1:
            query.pop(self.page_kwarg)
        else:
            query[self.page_kwarg] = str(valid_number)

        return f"{self.request.path}?{query.urlencode()}"

    def get(self, request, *args, **kwargs):
        valid_page_url = self.get_valid_page_url()
        if valid_page_url:
            return redirect(valid_page_url)
        return super().get(request, *args, **kwargs)

    def with_return_url(self, url, **params):
        """Добавить к url параметр next с текущим адресом list и доп. параметры."""
        params[self.return_url_param] = self.request.get_full_path()
        return f"{url}?{urlencode(params)}"

    def get_based_on_options(self):
        """
        Варианты для кнопки "создать на основании": все модели,
        у которых есть ForeignKey на текущую модель и есть страничка создания.
        """
        options = []
        for relation in self.model._meta.related_objects:
            if not isinstance(relation.field, models.ForeignKey):
                continue

            related_model = relation.related_model
            opts = related_model._meta

            if not self.request.user.has_perm(f"{opts.app_label}.add_{opts.model_name}"):
                continue

            try:
                create_url = reverse(f"main:{related_model._meta.model_name}_create")
            except NoReverseMatch:
                continue

            options.append(
                {
                    "title": related_model._meta.verbose_name,
                    "create_url": create_url,
                    "field_name": relation.field.name,
                }
            )
        return options

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        opts = self.model._meta
        user = self.request.user

        context["can_create"] = user.has_perm(f"{opts.app_label}.add_{opts.model_name}")
        context["can_update"] = user.has_perm(f"{opts.app_label}.change_{opts.model_name}")
        context["can_delete"] = user.has_perm(f"{opts.app_label}.delete_{opts.model_name}")

        model = self.model
        model_name = model._meta.model_name
        fields = self.get_fields()
        sortable_fields = self.get_sortable_fields()

        # Подготовка заголовков с информацией о сортировке
        headers = []
        sort_by = self.request.GET.get("sort_by")
        sort_order = self.request.GET.get("sort_order", "asc")

        for field in fields:
            is_sortable = field in sortable_fields
            header_info = {
                "display_name": field.verbose_name,
                "sortable": is_sortable,
            }

            if is_sortable:
                header_info["field_name"] = field.name
                header_info["is_sorted"] = sort_by == field.name
                header_info["sort_order"] = (
                    sort_order if header_info["is_sorted"] else None
                )
                header_info["next_sort_order"] = (
                    "desc" if header_info["sort_order"] == "asc" else "asc"
                )

            headers.append(header_info)

        context["headers"] = headers

        context["title"] = model._meta.verbose_name_plural
        context["create_url"] = self.with_return_url(
            reverse(f"main:{model_name}_create")
        )
        context["filter_form"] = self.get_filter_form()
        context["based_on_options"] = self.get_based_on_options()
        context["return_url"] = self.request.get_full_path()
        context["return_url_param"] = self.return_url_param

        rows = []
        for obj in context["object_list"]:
            values = []
            for field in fields:
                display_method = getattr(obj, f"get_{field.name}_display", None)
                val = display_method() if display_method else getattr(obj, field.name)
                values.append("—" if val is None or val == "" else val)

            rows.append(
                {
                    "pk": obj.pk,
                    "values": values,
                    "edit_url": self.with_return_url(
                        reverse(f"main:{model_name}_edit", args=[obj.pk])
                    ),
                    "delete_url": self.with_return_url(
                        reverse(f"main:{model_name}_delete", args=[obj.pk])
                    ),
                }
            )

        context["rows"] = rows
        context["pick"] = self.get_pick_context()
        return context

    def get_pick_context(self):
        """
        Режим выбора записи для формы (?pick=<ключ черновика>):
        вместо кнопок создания/изменения - "Выбрать" и "Отмена".
        "Выбрать" возвращает на форму с параметрами draft и picked=<pk>.
        """
        key = self.request.GET.get(PICK_PARAM)
        draft = get_draft(self.request, key)
        if draft is None:
            return None

        return_url = add_query(draft["return_url"], **{DRAFT_PARAM: key})
        return {
            "form_title": draft["form_title"],
            "field_title": draft["field_title"],
            "select_url": f"{return_url}&{PICKED_PARAM}=",
            "cancel_url": return_url,
        }


class BaseFormMixin(ReturnUrlMixin):
    """
    Общая логика форм создания и редактирования.

    Связанные записи (ForeignKey) выбираются не из выпадающего списка,
    а на странице списка: кнопка "Выбрать..." сохраняет введённое
    в черновик и переводит на список, после выбора форма открывается
    снова с теми же данными и выбранной записью.
    """

    template_name = "main/common/form.html"
    fields = "__all__"

    def get_success_url(self):
        return self.get_return_url()

    def get_form(self, form_class=None):
        """Форма с ограничениями ввода и выбором связанных записей через список."""
        form = super().get_form(form_class)
        for name, form_field in form.fields.items():
            apply_input_rule(form_field, self.model._meta.get_field(name))
            if isinstance(form_field, ModelChoiceField):
                form_field.widget = RelatedPickerWidget(
                    form_field.queryset.model,
                    attrs=form_field.widget.attrs,
                )
        return form

    def get_initial(self):
        """
        Если вернулись со страницы выбора (?draft=...&picked=...),
        восстановить введённые раньше значения и подставить выбранную запись.
        """
        initial = super().get_initial()
        draft = pop_draft(self.request, self.request.GET.get(DRAFT_PARAM))
        if draft is None:
            return initial

        for name, values in draft["data"].items():
            initial[name] = values if len(values) > 1 else values[0]
        for field in self.model._meta.fields:
            if isinstance(field, models.BooleanField) and field.name not in draft["data"]:
                initial[field.name] = False

        picked = self.request.GET.get(PICKED_PARAM)
        if picked:
            initial[draft["field_name"]] = picked
        return initial

    def post(self, request, *args, **kwargs):
        field_name = request.POST.get(PICK_PARAM)
        if field_name:
            return self.start_pick(field_name)
        return super().post(request, *args, **kwargs)

    def start_pick(self, field_name):
        """
        Нажата кнопка "Выбрать..." у поля field_name: форма не проверяется
        и не сохраняется, введённое кладётся в черновик, а пользователь
        переходит на список связанной модели в режиме выбора.
        """
        model_field = self.model._meta.get_field(field_name)
        if not isinstance(model_field, models.ForeignKey):
            return redirect(self.request.get_full_path())

        data = self.request.POST.copy()
        for key in ("csrfmiddlewaretoken", PICK_PARAM):
            data.pop(key, None)

        key = save_draft(
            self.request,
            data=dict(data.lists()),
            field_name=field_name,
            return_url=self.get_form_url(),
            form_title=self.get_form_title(),
            field_title=str(model_field.verbose_name),
        )
        related_list_url = reverse(f"main:{model_field.related_model._meta.model_name}_list")
        return redirect(add_query(related_list_url, **{PICK_PARAM: key}))

    def get_form_url(self):
        """Адрес формы без параметров черновика - сюда вернёмся после выбора."""
        query = self.request.GET.copy()
        for key in (DRAFT_PARAM, PICKED_PARAM):
            query.pop(key, None)
        query_string = query.urlencode()
        return f"{self.request.path}?{query_string}" if query_string else self.request.path

    def get_form_title(self):
        return self.model._meta.verbose_name

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["cancel_url"] = self.get_return_url()
        return context


class BaseModelCreateView(ModelPermissionMixin, BaseFormMixin, CreateView):
    """
    Вьюха - Общий шаблон для странички form при создании.
    Связные объекты (ForeignKey) можно подставить через query,
    """

    perm_action = "add"

    def get_initial(self):
        initial = super().get_initial()
        for field in self.model._meta.fields:
            if isinstance(field, models.ForeignKey) and field.name in self.request.GET:
                initial[field.name] = self.request.GET[field.name]
        return initial

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = f"Добавление: {self.model._meta.verbose_name}"
        return context

    def get_form_title(self):
        return f"Добавление: {self.model._meta.verbose_name}"


class BaseModelUpdateView(ModelPermissionMixin, BaseFormMixin, UpdateView):
    """
    Вьюха - Общий шаблон для странички form при редактировании.
    """

    perm_action = "change"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = f"Редактирование: {self.object}"
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        return super().post(request, *args, **kwargs)

    def get_form_title(self):
        return f"Редактирование: {self.object}"


class BaseModelDeleteView(ModelPermissionMixin, ReturnUrlMixin, DeleteView):
    """
    Вьюха - Общий шаблон для удаления.
    """

    perm_action = "delete"
    http_method_names = ["post"]

    def get_success_url(self):
        return self.get_return_url()

    def form_valid(self, form):
        try:
            result = super().form_valid(form)
            return result
        except (ProtectedError, RestrictedError) as e:
            messages.error(
                self.request,
                "Невозможно удалить запись: она используется в других местах. "
                "Пожалуйста, удалите связанные данные или отмените операцию.",
            )
            return redirect(self.get_success_url())
