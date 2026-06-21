# anime-notif

Fetches the latest episode of a bunch of anime from MyAnimeList, and sends a MacOS notification when it finds something new.
The list needs to be provided through a Markdown file.

> **Why do I need to pass in a markdown file?**
> 
> This was meant to read a file from my Obsidian vault and then run a background job based on that.
> You are free to replace the call to `parse_markdown` with a YAML parser instead. 

### Markdown File Guide

Anything in a bullet point list is picked up by the `anime-notif` uv script.
The entries must be in the following order:
Anime / Show Name, URL, Adapter (in case the show is not on MyAnimeList)
Eg:

```
- FMA, https://myanimelist.net/anime/5114/Fullmetal_Alchemist__Brotherhood, myanimelist
(or)
- FMA, https://myanimelist.net/anime/5114/Fullmetal_Alchemist__Brotherhood
```

### Repo setup

```
uv run main.py <path_to_markdown_file>
```

You would want to set this up as a cron job calling an executable shell script with the command above.

### Guide to customization

The project currently works this way:

1. Go through every `<name,url,adapter_name>` tuple within a bullet point in the markdown file
2. Pass the url to the adapter function, which then fetches the list of episodes
3. Check if the set of new episodes are different from what's already saved on disk (initially there's nothing)
4. Float these differences up via native notifications

If you want to add more providers, just add an adapter function.
An adapter should take a name string and a url string,
and then return a dictionary that maps from the name to the current episode.

The url should potentially contain a sublink to a page with episode data.


*Currently this works only on MacOS, with MyAnimeList.*

