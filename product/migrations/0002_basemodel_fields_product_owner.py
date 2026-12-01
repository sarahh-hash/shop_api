import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('product', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name=model_name,
            name='created_at',
            field=models.DateTimeField(auto_now_add=True, default=django.utils.timezone.now),
            preserve_default=False,
        )
        for model_name in ('category', 'product', 'review')
    ] + [
        migrations.AddField(
            model_name=model_name,
            name=field_name,
            field=models.BooleanField(default=default),
        )
        for model_name in ('category', 'product', 'review')
        for field_name, default in (('is_active', True), ('is_deleted', False))
    ] + [
        migrations.AddField(
            model_name='product',
            name='owner',
            field=models.ForeignKey(
                null=True, on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL
            ),
        ),
    ]
