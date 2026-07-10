# register.py
from customer import Customer
from database import db_query
import random

def SignUp(username, password, name, age, city):
    """
    Registers a new user non-interactively and returns the account_number.
    """
    while True:
        account_number = random.randint(10000000, 99999999)
        temp = db_query("SELECT account_number FROM customers WHERE account_number=?", (account_number,))
        if not temp:
            break
    cobj = Customer(username, password, name, age, city, account_number)
    cobj.createuser()
    return account_number

def SignIn():
    pass
