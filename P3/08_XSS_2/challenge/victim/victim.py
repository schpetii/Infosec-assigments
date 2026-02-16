#!/usr/bin/env python3

import time

from selenium import webdriver
from selenium.webdriver.common.by import By


def get_driver(remote):
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-setuid-sandbox")

    return webdriver.Remote(command_executor=remote, options=options)


def login(driver, url, username, password):
    driver.get(url)

    username_input = driver.find_element(By.ID, "login_username")
    username_input.send_keys(username)

    password_input = driver.find_element(By.ID, "login_password")
    password_input.send_keys(password)

    submit_button = driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
    submit_button.click()


def main():
    url = "http://xss2:8008"

    with open("./password.txt", "r") as file:
        password = file.readline().rstrip("\n")

    for _ in range(5):
        try:
            driver = get_driver("http://selenium:4444")
            print(f"Connected to driver {driver}", flush=True)
            break
        except:
            print("Failed to connect to remote driver, retrying", flush=True)
            time.sleep(1)

    assert driver, "Failed to connect to remote driver, aborting"

    login(driver, f"{url}/login", "admin", password)

    while True:
        driver.get(f"{url}/safeguard")
        time.sleep(2)


if __name__ == "__main__":
    main()
