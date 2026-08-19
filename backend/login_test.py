import requests

url = "http://localhost:8000/api/auth/login"
payload = {"email": "teacher@test.com", "password": "password123"}
resp = requests.post(url, json=payload)
print("Status:", resp.status_code)
print("Response:", resp.text)
