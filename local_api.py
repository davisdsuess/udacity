import requests

URL = "http://127.0.0.1:8000"

# Send a GET to the root of the API
r = requests.get(URL, timeout=10)

# print the status code
print(f"Status Code: {r.status_code}")
# print the welcome message
print(f"Result: {r.json()['message']}")


data = {
    "age": 37,
    "workclass": "Private",
    "fnlgt": 178356,
    "education": "HS-grad",
    "education-num": 10,
    "marital-status": "Married-civ-spouse",
    "occupation": "Prof-specialty",
    "relationship": "Husband",
    "race": "White",
    "sex": "Male",
    "capital-gain": 0,
    "capital-loss": 0,
    "hours-per-week": 40,
    "native-country": "United-States",
}

# Send a POST with the data above to the inference endpoint
r = requests.post(f"{URL}/data/", json=data, timeout=10)

# print the status code
print(f"Status Code: {r.status_code}")
# print the result
print(f"Result: {r.json()['result']}")
