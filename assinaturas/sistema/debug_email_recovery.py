from api import app, init_db
from urllib.parse import urlparse, parse_qs

init_db()
client = app.test_client()
email = 'oldmail@example.com'
new_email = 'newmail@example.com'
client.post('/users/register', json={'email': email, 'password': '12345678'})
resp = client.post('/users/forgot-email', json={'identifier': email, 'altEmail': 'backup@example.com'})
print('FORGOT', resp.status_code)
print('FORGOT_JSON', resp.get_json())
q = parse_qs(urlparse(resp.get_json()['resetLink']).query)
print('QUERY', q)
reset = client.post('/users/reset-email', json={'email': email, 'token': q['token'][0], 'newEmail': new_email})
print('RESET', reset.status_code)
print('RESET_JSON', reset.get_json())
