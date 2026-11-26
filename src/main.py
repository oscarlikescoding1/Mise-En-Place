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