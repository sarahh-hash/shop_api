from django.test import TestCase
from datetime import date
from unittest.mock import patch
# Create your tests here.
from django.core import mail
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken
from product.models import Category, Product
from users.models import CustomUser


class ProductCreationAgeTests(APITestCase):
    products_url = '/api/v1/products/'
    users_url = '/api/v1/users/'

    def setUp(self):
        category = Category.objects.create(name='Книги')
        self.product_data = {
            'title': 'Книга',
            'description': 'Описание',
            'price': '100.00',
            'category': category.pk,
        }

    def register_and_log_in(self, birthdate):
        credentials = {'email': 'reader@example.com', 'password': 'my-test-password'}
        response = self.client.post(
            f'{self.users_url}registration/', {**credentials, 'birthdate': birthdate}, format='json'
        )
        self.assertEqual(response.status_code, 201)
        user_id = response.data['user_id']
        response = self.client.post(
            f'{self.users_url}confirm/', {'user_id': user_id, 'code': mail.outbox[0].body}
        )
        self.assertEqual(response.status_code, 200)
        response = self.client.post(f'{self.users_url}jwt/', credentials)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(AccessToken(response.data['access'])['birthdate'], birthdate)
        response = self.client.post(f'{self.users_url}jwt/refresh/', {'refresh': response.data['refresh']})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(AccessToken(response.data['access'])['birthdate'], birthdate)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        return user_id

    @patch('common.validators.timezone.localdate', return_value=date(2026, 11, 30))
    def test_can_create_product_on_eighteenth_birthday(self, localdate):
        user_id = self.register_and_log_in('2008-11-30')
        CustomUser.objects.filter(pk=user_id).update(birthdate=None)
        response = self.client.post(self.products_url, self.product_data)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Product.objects.get(pk=response.data['id']).owner_id, user_id)

    @patch('common.validators.timezone.localdate', return_value=date(2026, 11, 30))
    def test_rejects_user_before_eighteenth_birthday(self, localdate):
        self.register_and_log_in('2008-12-01')
        response = self.client.post(self.products_url, self.product_data)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.data['detail'], 'Вам должно быть 18 лет, чтобы создать продукт.')
        self.assertFalse(Product.objects.exists())

    def test_rejects_null_birthdate(self):
        self.register_and_log_in(None)
        response = self.client.post(self.products_url, self.product_data)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.data['detail'], 'Укажите дату рождения, чтобы создать продукт.')
        self.assertFalse(Product.objects.exists())

    def test_rejects_legacy_token_without_birthdate_claim(self):
        user = CustomUser.objects.create_user(email='legacy@example.com', is_active=True, birthdate=date(1990, 1, 1))
        token = AccessToken.for_user(user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        response = self.client.post(self.products_url, self.product_data)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.data['detail'], 'Укажите дату рождения, чтобы создать продукт.')