import os
import tempfile
import unittest
from urllib.parse import parse_qs, urlparse

import api
from api import app, init_db


class PasswordRecoveryTests(unittest.TestCase):
    def setUp(self):
        fd, self.db_path = tempfile.mkstemp(prefix='recovery-test-', suffix='.db')
        os.close(fd)
        api.DB_FILE = self.db_path
        init_db()
        self.client = app.test_client()

    def tearDown(self):
        # Não removemos o arquivo temporário aqui para evitar bloqueio do SQLite
        # em ambientes Windows durante a execução dos testes.
        return None

    def test_forgot_password_generates_reset_link(self):
        self.client.post('/users/register', json={
            'email': 'recuperar@example.com',
            'password': '12345678'
        })

        response = self.client.post('/users/forgot-password', json={
            'email': 'recuperar@example.com'
        })

        self.assertEqual(response.status_code, 200)
        self.assertIn('message', response.get_json())

    def test_forgot_email_flow_generates_recovery_link(self):
        email = 'emailrecovery@example.com'
        alt_email = 'backup@example.com'

        self.client.post('/users/register', json={
            'email': email,
            'password': '12345678'
        })

        response = self.client.post('/users/forgot-email', json={
            'identifier': 'emailrecovery@example.com',
            'altEmail': alt_email,
        })

        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn('message', data)
        self.assertIn('resetLink', data)

    def test_reset_email_flow_works_with_token(self):
        email = 'oldmail@example.com'
        new_email = 'newmail@example.com'

        self.client.post('/users/register', json={
            'email': email,
            'password': '12345678'
        })

        forgot_response = self.client.post('/users/forgot-email', json={
            'identifier': email,
            'altEmail': 'backup@example.com',
        })
        forgot_data = forgot_response.get_json()

        parsed = urlparse(forgot_data['resetLink'])
        query = parse_qs(parsed.query)

        reset_response = self.client.post('/users/reset-email', json={
            'email': email,
            'token': query['token'][0],
            'newEmail': new_email,
        })

        self.assertEqual(reset_response.status_code, 200)
        self.assertIn('E-mail alterado com sucesso', reset_response.get_json()['message'])

        login_response = self.client.post('/users/login', json={
            'email': new_email,
            'password': '12345678',
        })

        self.assertEqual(login_response.status_code, 200)

    def test_reset_password_flow_works_with_token(self):
        email = 'resetflow@example.com'
        new_password = '87654321'

        self.client.post('/users/register', json={
            'email': email,
            'password': '12345678'
        })

        forgot_response = self.client.post('/users/forgot-password', json={'email': email})
        forgot_data = forgot_response.get_json()

        self.assertEqual(forgot_response.status_code, 200)
        self.assertIn('resetLink', forgot_data)

        parsed = urlparse(forgot_data['resetLink'])
        query = parse_qs(parsed.query)

        self.assertIn('token', query)
        self.assertIn('email', query)

        reset_response = self.client.post('/users/reset-password', json={
            'email': query['email'][0],
            'token': query['token'][0],
            'password': new_password,
        })

        self.assertEqual(reset_response.status_code, 200)
        self.assertIn('Senha alterada com sucesso', reset_response.get_json()['message'])

        login_response = self.client.post('/users/login', json={
            'email': email,
            'password': new_password,
        })

        self.assertEqual(login_response.status_code, 200)
        self.assertEqual(login_response.get_json()['user']['email'], email)


if __name__ == '__main__':
    unittest.main()
