from celery import shared_task
from time import sleep
from datetime import timedelta
from django.utils import timezone
from product.models import Product

@shared_task
def download():
    print("started...")
    sleep(15)
    # raise ValueError
    print("stop.")
    return "OK"
@shared_task
def count_products():
    count = Product.objects.count()
    print(f"Всего товаров в магазине: {count}")
    return count
@shared_task
def delete_old_products():
    old_date = timezone.now() - timedelta(days=365)

    deleted_count, _ = Product.objects.filter(
        updated_at__lt=old_date
    ).delete()

    return f"Удалено товаров: {deleted_count}"