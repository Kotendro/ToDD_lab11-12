from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db.models.signals import post_save
from django.dispatch import receiver

User = get_user_model()


@receiver(post_save, sender=User)
def sync_staff_group(sender, instance, **kwargs):
    """Автоматически добавляет пользователей is_staff в группу Staff"""

    if instance.is_superuser:
        return

    staff_group, _ = Group.objects.get_or_create(name="Staff")
    if instance.is_staff:
        instance.groups.add(staff_group)
    else:
        instance.groups.remove(staff_group)
