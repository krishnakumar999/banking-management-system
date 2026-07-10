# bank.py
from database import db_query
import datetime

class Bank:
    def __init__(self, username, account_number):
        self.__username = username
        self.__account_number = account_number

    def get_balance(self):
        temp = db_query("SELECT balance FROM customers WHERE username=?", (self.__username,))
        return temp[0][0] if temp else 0

    def balance_enquiry(self):
        temp = db_query("SELECT balance FROM customers WHERE username=?", (self.__username,))
        print(f"{self.__username} Balance is {temp[0][0] if temp else 0}")

    def deposit(self, amount):
        temp = self.get_balance()
        new_balance = temp + amount
        db_query("UPDATE customers SET balance=? WHERE username=?", (new_balance, self.__username))
        db_query(
            "INSERT INTO transactions (timedate, account_number, remarks, amount) VALUES (?, ?, ?, ?)",
            (str(datetime.datetime.now()), self.__account_number, "Amount Deposit", amount)
        )

    def withdraw(self, amount):
        current_balance = self.get_balance()
        if amount > current_balance:
            return False
        new_balance = current_balance - amount
        db_query("UPDATE customers SET balance=? WHERE username=?", (new_balance, self.__username))
        db_query(
            "INSERT INTO transactions (timedate, account_number, remarks, amount) VALUES (?, ?, ?, ?)",
            (str(datetime.datetime.now()), self.__account_number, "Amount Withdraw", -amount)
        )
        return True

    def fund_transfer(self, receive_acc, amount):
        current_balance = self.get_balance()
        if amount > current_balance:
            raise Exception("Insufficient Balance")
        temp2 = db_query("SELECT balance, username FROM customers WHERE account_number=?", (receive_acc,))
        if not temp2:
            raise Exception("Receiver Account Number does not exist.")
        receiver_balance = temp2[0][0]
        receiver_username = temp2[0][1]
        new_balance_sender = current_balance - amount
        new_balance_receiver = receiver_balance + amount
        db_query("UPDATE customers SET balance=? WHERE username=?", (new_balance_sender, self.__username))
        db_query("UPDATE customers SET balance=? WHERE username=?", (new_balance_receiver, receiver_username))
        db_query(
            "INSERT INTO transactions (timedate, account_number, remarks, amount) VALUES (?, ?, ?, ?)",
            (str(datetime.datetime.now()), self.__account_number, f"Fund Transfer to {receive_acc}", -amount)
        )
        db_query(
            "INSERT INTO transactions (timedate, account_number, remarks, amount) VALUES (?, ?, ?, ?)",
            (str(datetime.datetime.now()), receive_acc, f"Fund Transfer From {self.__account_number}", amount)
        )
