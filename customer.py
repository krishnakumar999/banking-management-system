# customer.py
from database import db_query

class Customer:
    def __init__(self, username, password, name, age, city, account_number):
        self.__username = username
        self.__password = password
        self.__name = name
        self.__age = age
        self.__city = city
        self.__account_number = account_number

    def createuser(self):
        # Insert user row (expects 'savings' column present)
        db_query(
            "INSERT INTO customers (username, password, name, age, city, balance, savings, account_number, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (self.__username, self.__password, self.__name, self.__age,
             self.__city, 0, 0, self.__account_number, 1)
        )
