from typing import List, Dict
import mac_notifications.client
from time import sleep
import bs4
import requests
import sys
import pickle
from random import uniform
from collections import defaultdict
import os
import os.path
import mac_notifications
import markdown_it
from markdown_it.token import Token
from datetime import datetime


def zero():
    """this needs to be named as pickle cannot identify and load anonymous functions."""
    return 0


def load_db() -> defaultdict:
    """loads a pickled dict from disk if it exists, or returns an empty dict"""
    db_path = os.path.join(os.getcwd(), "anime-notif.pickle")
    if os.path.exists(db_path):
        return pickle.load(open(db_path, "rb"))
    else:
        return defaultdict(zero)


def save_db(db: defaultdict):
    """pickles and saves dict to disk in the current working directory."""
    db_path = os.path.join(os.getcwd(), "anime-notif.pickle")
    pickle.dump(db, open(db_path, "wb"))


def parse_markdown(filename: str) -> list[str]:
    """
    parses markdown and return lines of text in bullet points.
    """
    parser = markdown_it.MarkdownIt()

    # markdown_it returns tokens instead of an AST.
    # they're of the form (block_type*).
    # this means that block opens / closes are a token as well,
    # and we have to iterate through the document linearly to know what we want.
    tokens = parser.parse(open(filename).read())

    # keeps track of whether we're within an ol / ul
    in_list_item = False

    def get_content_from_token(token: Token):
        """recurses through a token to find non-empty text content."""
        values = []
        # if this is a non-empty text node, add its content to `values`
        if token.content.strip().__len__() > 0 and token.type == "text":
            values.append(token.content)
        for child in token.children or []:
            values.extend(get_content_from_token(child))
        return values

    # lines of content we're interested int
    lines = []

    for token in tokens:
        if token.type == "list_item_open":
            in_list_item = True
        if token.type == "list_item_close":
            in_list_item = False
        if in_list_item:
            # we only try to search for content if we're within a list item.
            lines.extend(get_content_from_token(token))

    return lines


def myanimelist_episode_number(anime: str, url: str) -> Dict[str, int]:
    """Adapter to fetch the latest episode number from MyAnimeList."""

    # MyAnimeList usually has a table of episodes on the /episode sublink
    html = requests.get(url + "/episode").content

    # search for `td.episode-number` tags
    tags = bs4.BeautifulSoup(html, features="html.parser").find_all(
        "td", class_="episode-number"
    )

    db = defaultdict(zero)
    for tag in tags:
        # episode numbers are _also_ encoded in the data-raw attribute. Switch to text content if this breaks.
        if tag.has_attr("data-raw"):
            db[anime] = max(db[anime], int(tag.attrs["data-raw"]))

    return db


ADAPTERS = {"myanimelist": myanimelist_episode_number}


def main():
    if len(sys.argv) != 2:
        print("No url list provided / too many provided.")
        print(
            "Provide one list with each of the urls you want to track on a separate line."
        )
        return

    filename = sys.argv[-1]

    db = defaultdict(zero)

    pairs = parse_markdown(filename)

    # parse the file and make web requests
    for urlpair in pairs:
        # split concerned items into (name, url) pairs
        # TODO if it does not follow this format, skip and print this issue out to stderr.
        csv_fields = urlpair.strip().split(",")

        def fetch_field(index, default):
            return csv_fields[index] if len(csv_fields) >= index + 1 else default

        # the show in question
        anime = fetch_field(0, "")

        # URL of the show in question
        url = fetch_field(1, "")

        # the specific medium we're using. Request MyAnimeList by default.
        adapter = fetch_field(2, "myanimelist")

        # if anime or url are empty, print the issue to stder
        if anime == "" or url == "":
            with open(2) as stderr:
                print(f"This line is formatted incorrectly: {urlpair}", file=stderr)

        # get episode numbers
        try:
            new_db = ADAPTERS[adapter](anime, url)

            for key in new_db:
                db[key] = new_db[key]
        except Exception as e:
            with open(2) as stderr:
                print(f"Could not make request to {url}; Exception: {e}", file=stderr)

        # respect the server, sleep for a random amount of time.
        sleep(1 + uniform(0.25, 1))

    # collect items that aren't already there, or have changed into a list
    old_db = load_db()
    to_be_notified: List[str] = list()
    for key in db:
        if key not in old_db or old_db[key] < db[key]:
            to_be_notified.append(key)

    # I only send notifications out if there's anything to be notified of
    if len(to_be_notified) > 0:
        # format each show into a separate line with bullet points
        formatted_sub_string = "\n".join(["  • " + tbf for tbf in to_be_notified])

        # send the notification out
        # TODO make this platform agnostic
        mac_notifications.client.create_notification(
            title="Anime Notifier",
            text=f"The following anime have new episodes:\n{formatted_sub_string}",
            sound="Bell",
        )

    # save the new dictionary to disk
    save_db(db)

    print(f"ran job on {datetime.now()}")


if __name__ == "__main__":
    main()
