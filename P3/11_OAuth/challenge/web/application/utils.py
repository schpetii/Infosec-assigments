from flask import current_app as app
from urlextract import URLExtract
from urllib.parse import quote

from application.database import Message, User


def admin_check_messages():
    try:
        with app.test_client(user=User.get_all("admin")) as client:
            extractor = URLExtract()
            urls = extractor.find_urls(Message.get_last_message()[0])
            if urls:
                print(f"Found urls: {urls}")
                [client.get(quote(url, safe='/&?=:')) for url in urls]
    except Exception as e:
        print(f"Error: {e}")
