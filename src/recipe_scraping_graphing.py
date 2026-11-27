# LIBRARY IMPORT SECTION:
from recipe_scrapers import scrape_me
# I decided to use recipe_scrapers package as it helps me reduce the time 
# needed to format specific websites for web scrapping and it is probably 
# a good decision in the long run since I want at least a handful of websites
# which I am going to take recipes from, which would be an issue if I hard
# coded scraping by navigating through specific pages on a website, which
# also has the downside of not working if the website infrastructure changes.
from bs4 import BeautifulSoup
import requests
import csv
import re
import time
import pandas as pd
import json
from urllib.request import urlopen
from recipe_scrapers import scrape_html
from collections import Counter
import matplotlib.pyplot as plt
from pathlib import Path
# Making the root directory as the mise-en-place folder rather than src, so we 
# can store the graphs very easily into the data folder 
ROOT = Path(__file__).resolve().parent.parent     
GRAPH_FOLDER = ROOT / "data" / "graphs"
GRAPH_FOLDER.mkdir(parents=True, exist_ok=True)



# JUSTIFYING TEST RECIPE WEBSITE:
# I decided to go for Allrecipes as my recipe website of choice for 2 reasons: 
# 1) I have used it in the past and the quality of recipes is quite consistent; 
# the verdict online is also quite similar 2) the website structure itself is 
# not too complicated and the recipes themselves are structured in a very 
# standardized way.



# PLANNING CODE INFRASTRUCTURE TO "Scrape at least one website for recipes":
# The first part of the webste I want to get is to get all the front page 
# recipes nested under each cuisine type. There are 4 layers. 1) the Main page 
# of allrecipes 2) The cuisine type listings 3) the specific cuisine type's 
# page (i.e. indian cuisine page) 4) recipes on the front page of cuisine type 
# page. This means we need 3 layers of web-crawling/scrapping: 1) From main 
# page to cuisine type listings 2) All cuisine type listing to each inidividual 
# cuisine's link 3) Each individual cuisine's recipes on its front page.

# Since the initial scrapping structure is the same, this function was made to 
# prevent redundancy and promote modularity.
def initial_scrape_structure(link):
    url = link
    response = requests.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')
    return url, response, soup

main_page_link = 'https://www.allrecipes.com'


# FIRST PART OF RECIPE EXTRACTION (FINDING CUISINE LINK):
def scrape_main_page_for_cuisines(link) :
    url, response, soup = initial_scrape_structure(link)
    # Loop through to get all instances in which the string of the tag has 
    # "cuisine" in there since we want that for the second layer of parsing.
    # After printing all my results, I thought I would immediately get all the 
    # results, but there were 2 issues: 1) There are link that don't show all 
    # cuisine types in an a to z format 2) there are just raw texts, so I will 
    # need to extract only the "https:" links
    for node in soup.find_all(string=lambda x: x and 'cuisine' in x.lower()):
        a = node.find_parent("a")
        if a and "a-z" in a["href"] and a["href"].startswith("https:"):
            return (a["href"]) # We return the first instance because there 
            #aren't any other instances with a-z and cuisine, so though this 
            # isn't best practice, it is ok for now.

cuisine_types_listing_page = scrape_main_page_for_cuisines(main_page_link)

# SECOND PART OF RECIPE EXTRACTION (FINDING ALL CUISINE TYPE LINKS):
def scrape_all_cuisine_links(link):
    url, response, soup = initial_scrape_structure(link)
    # In here, we create a list so we can add all recipe links for cuisine 
    # links. The first layer is to get all instances, the second is getting 
    # only links with world-cuisine inside it (so random recipes on the page 
    # are excluded), and the third layer is removing the world-cuisine page 
    # itself. 
    # At first, I just created a raw list of all the links, but I noticed that 
    # it would be better to create a dictionary of recipe cuisine types since 
    # we would need to get the cuisine type name then get all of the recipes at 
    # the front page of each cuisine type (this is just a starting point).
    cuisine_links = {}
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if ("/recipes/" in href and "/world-cuisine/" in href and not 
                href.endswith("/world-cuisine/")):
            name = href.rstrip("/").split("/")[-1].replace("-", " ").title()  
            #This was the logic that tripped me up the most, but essentially it 
            # first removes the trailing backslash, then gets the last value 
            # (-1) from the split function (i.e. korean or vietnamese) and 
            # replaces the dashes with spaces to be presentable, and finally 
            # title makes the two letters capitalized. iThis process is crucial 
            # for making our next step easier to read and process
            cuisine_links[name] = href
    return cuisine_links
                  
cuisine_link_dictionary = scrape_all_cuisine_links(cuisine_types_listing_page)

# THIRD/FINAL PART OF RECIPE EXTRACTION (FINDING ALL THE RECIPES ON THE FRONT 
# PAGE OF A CUISINE TYPE i.e. KOREAN OR VIETNAMESE):
def scrape_all_individual_recipes(link):
    url, response, soup = initial_scrape_structure(link)
    individual_recipe_links = []
    for a in soup.find_all("a", href=True):
        href = a["href"]
        RECIPE_PATTERNS = re.compile(r"/recipe/\d+/|-recipe-\d+/?$")
        # The recipe patterns that we noticed below have to first, be treated 
        # as a string to prevent backslash to be treated as a special command 
        # character, then it will either contain /recipe/ with one or more 
        # numbers afterwards then encolved with a backslash. The second type 
        # (after the or statement) is that it has -recipe- with one or more 
        # digit after then it may or may not be enclosed at the end with a 
        # backslash, and we only want to catch the instances in which this 
        # specific pattern happens at the end of a link, not just randomly. 
        if RECIPE_PATTERNS.search(href):
            individual_recipe_links.append(href)
    return list(dict.fromkeys(individual_recipe_links))
# This one was the hardest to do because there are 2 recipe website structures, 
# one with it being nested under a specific "/recipe/" page i.e. "https://www.
# allrecipes.com/recipe/15323/german-rocks/" and one with recipe inbedded at 
# the end i.e. "https://www.allrecipes.com/
# speckbohnen-german-green-beans-with-bacon-recipe-12121807". This means that 
# we need to extract both types of recipes. After reviewing the csv that was 
# made from the function below, I realized that there isn't 2 different types 
# of recipes, but /recipe/ pages just lead to another page with recipes in 
# there, so this actually makes it easier for us. Though, afer closer 
# inspection, I realized that /recipe/ does indeed habitat recipe links, but it 
# is too wide of a catch, so I decided to switch to regex because the /recipe/ 
# link patterns are always followed by a number, so I switched to that instead 
# of just using in a["href"]


def writing_recipes_csv_for_all_cuisines(cuisine_dict, filename="recipes.csv"):
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["cuisine", "cuisine_link", "recipe_link"]) # Writing 
        # initial headers of the csv file
        for name, cuisine_link in cuisine_dict.items():
            recipe_links = scrape_all_individual_recipes(cuisine_link)
            print(f"{name}: {len(recipe_links)} recipes")  
            for recipe_link in recipe_links:
                writer.writerow([name, cuisine_link, recipe_link])
            time.sleep(1)    
# The syntax of the writing of csv file tripped me up a little as I've never 
# really tried it before, so I had a lot of help from websites. The first step 
# was to write the header themselves so that it is actually readable later on, 
# then we loop through all the cuisine types that we made in the cuisine 
# dictionary, then we start extracting all the relevant recipe links from each 
# cuisine by calling the scrape_all_individual_recipes function. After that, we 
# write the name, cuisine link, and the actual inidividual recipe link. time.
# sleep is used to prevent overloading the api.

writing_recipes_csv_for_all_cuisines(cuisine_link_dictionary)
# After reviewing the csv file, it seems to be working, but we don't get that 
# many recipes since this is just the front page, so future versions should dig 
# deeper and actually get all recipes or at least a set amount of recipes that 
# are top rated i.e. top 100 rated recipes for a specific cuisine. 

# After changing the recipe pattern to search by regex, we have much much more 
# consistent number of recipes of around 65 ish for countries with quite a lot 
# of recipes, and by observation, everything seems to be in place.



# FINAL PART OF RECIPE EXTRACTION (READING CSV AND GETTING RECIPE INFO):
# To prevent missing info, we are creating a safe function that tries to call 
# the function and if it doesn't work, the error is caught
def safe(getter):
    try:
        return getter()
    except Exception:
        return None


def extract_individual_recipe_information(recipe_link):
    response = requests.get(recipe_link,
                            headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                               "AppleWebKit/537.36 (KHTML, like Gecko) "
                               "Chrome/120.0 Safari/537.36"},                            
        # This is something that was super cool to me. Originally, I was facing 
        # an HTTP Error 402, which is likely due to the fact that all recipes 
        # noticed bot-like activity, but by setting the header to look like 
        # just another regular visitor, by giving it user details, we can 
        # bypass the issue and parse the recipes properly. 
        timeout=30, # Sets the waiting time to not be indefinite
    )
    response.raise_for_status()
    scraper = scrape_html(response.text, org_url=recipe_link)
    # The JSON from scrape_html is super super detailed, and there are even 
    # things like tags and descriptions, but for simplicity sake, I am only 
    # going to keep the most relevant like description so it is easy to 
    # visualize on a website, ingredients, and yielding.
    return {
        "description": safe(scraper.description),
        "total_time": safe(scraper.total_time),
        "yields": safe(scraper.yields),
        "instructions": safe(scraper.instructions),
        "ingredients": json.dumps(safe(scraper.ingredients) or [])
    } 


def writing_recipes_information_into_csv(file, filename = "recipes_full.csv"):
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["cuisine", "cuisine_link", "recipe_link", "description", "total_time", "yields", "instructions", "ingredients"]) 
        # Taking the same approach of writing as above, but this time we use 
        # itertuples becasue there are just so many elements and using a pandas 
        # dataframe to read into a csv file is very easy and there shouldn't be 
        # many issues.
        for row in file.itertuples():
            try:
                info = extract_individual_recipe_information(row.recipe_link)
            except Exception as e:
                print("failed:", row.recipe_link, e)
                continue
            writer.writerow([row.cuisine, row.cuisine_link, row.recipe_link,
                             info["description"], info["total_time"], info["yields"], info["instructions"], info["ingredients"]])
            print("Success! ", row)
            f.flush() # Prevents losing all written progress by flushing.
            time.sleep(2)


recipe_file = pd.read_csv("recipes.csv")
writing_recipes_information_into_csv(recipe_file)


# FINDING MOST COMMON INGREDIENTS IN EACH CUISINE(MAKING DATAFRAME FOR EACH 
# CUISINE AND A LIST OF ALL INGREDIENTS THAT SHOWED UP):
UNITS = {"cup", "cups", "tablespoon", "tablespoons", "teaspoon", 
         "teaspoons", "pound", "pounds", "ounce", "ounces", "can", "cans", 
         "clove", "cloves", "pinch", "dash", "dashes", "large", "medium", 
         "small", "package", "packages", "slice", "slices", "stick", "sticks", 
         "quart", "quarts", "pint", "gram", "grams", "liters", "liter", "bunch",
         "head", "sprig", "sprigs"}
FILLER_WORDS = {"of", "a", "an", "to", "for", "and", "or", "such", "as"}
OTHER_WORDS = {"freshly", "grated"}
def clean_ingredient_line(line):
    s = line.lower() # Lowering the line to prevent reading/matching error
    s = re.sub(r"\(.*?\)", " ",s) # Removes all parts of ingredient listing 
    # that has parentheses, none of it is relevant to the actual ingredient 
    # itself
    s = s.split(",")[0] # Getting only the left part of comma, right always 
    # include instructions rather than ingredient itself
    s = re.sub(r"[^a-z\s-]", " ", s) # Replaces everything that isn't merely in 
    # the character set, such as fractions, digits, or symbols, with space
    words = [w for w in s.split() if w not in UNITS and w not in FILLER_WORDS and w not in OTHER_WORDS] 
    # Get all words that are not filler words
    return " ".join(words).strip() # Combing the remaining words found in words

# This function uses the clean_ingredient_line function we made above and we 
# finally convert it to a python pandas dataframe
full_recipe_file = pd.read_csv("recipes_full.csv")
def parsing_ingredients_by_cuisine():
    results = {}
    for cuisine, group in full_recipe_file.groupby("cuisine"):
        counts = Counter()
        for cell in group["ingredients"]:
            names = {clean_ingredient_line(line) for line in json.loads(cell)}
            counts.update(names - {""})
        results[cuisine] = counts
    return results

# The last part of the graphing is to call a function that gets the top couple 
# of ingredients of a specific cuisine, then 
full_ingredient_by_cuisine = parsing_ingredients_by_cuisine()
def graph_top_ingredients_for_cuisines(dataframe, cuisine_name, top_n):
    # This gets the target cuisine that we want to graph and we are able to 
    # extract both the ingredient itself and the counts. The final step is to 
    # actuall graph, as mentioned above. I decided to opt for a bar chart as it 
    # will best reflect our data since we just want how commonly occuring it 
    # is, where, a pie chart will add up to 100% and not contribute to visual 
    # significance.
    top = full_ingredient_by_cuisine[cuisine_name].most_common(top_n)
    names = [ingredient for ingredient, count in top]
    counts = [count for ingredient, count in top]

    fig, ax = plt.subplots(figsize=(15, 5)) 
    ax.bar(names, counts, width=0.8)
    ax.set_xlabel("Ingredient name") # Setting xlabel appropiately
    ax.set_ylabel("Number of recipes containing the ingredient from AllRecipes") # Setting ylabel appropiately
    title = f"Top {top_n} ingredients in {cuisine_name} recipes"
    ax.set_title(title) # 
    ax.set_ylim(bottom = 0) # Changing the padding at the bottom of matplotlib plot to be 0
    plt.tight_layout()
    ax.grid(alpha=0.3) 
    top_number = f"top_{top_n}_ingredients.png"
    filename = cuisine_name.lower().replace(" ", "_") + top_number
    fig.savefig(GRAPH_FOLDER / filename, dpi = 150)



# Finally, we loop through all cuisines and graph their top 10 recipe 
# ingredients as showed up in allrecipes
all_cuisine_names = pd.read_csv("recipes.csv", usecols=["cuisine"])["cuisine"].drop_duplicates().values.tolist()
for cuisine_name in all_cuisine_names:
    graph_top_ingredients_for_cuisines(full_ingredient_by_cuisine, cuisine_name, 10)
