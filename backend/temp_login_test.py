import requests, json, os

def main():
    url = 'http://localhost:8000/api/auth/login'
    payload = {"email": "teacher@test.com", "password": "password123"}
    resp = requests.post(url, json=payload)
    print('Status:', resp.status_code)
    print('Body:', resp.text)

if __name__ == '__main__':
    main()
