# IMPORTING THE LIBRARIES:
import matplotlib.pyplot as plt
import streamlit as st
import csv
import json
import re
from recipe_scraping_graphing import loading_ingredient_data, clean_ingredient_line
from pathlib import Path
import pandas as pd


# The second tab of our pantry ingredient, logically has 3 parts: 1) you first 
# load the csv file of all the user's ingredients, which is saved locally (if 
# none, then it makes one) 2) user can enter details about new ingredients they 
# have and modify old ones as desired (latter part will be implemented later), 
# and 3) one user submits one entry, it writes the entry into the csv file and 
# the tab goes back to part 1 of loading the csv file again. The structure of 
# the columns and details are inspired by a google sheets I created a while 
# back for my own pantry tracking and it was quite helpful for keeping items 
# fresh and thinking of what food I can make at a given day. If you haven't 
# notcied, I decided to pivot away from a manual entry in a google sheets as it 
# is not that cohesive and may make user more hesistant to enter ingredients 
# due to the extra work, and furthermore, it may be more reliant on good 
# internet since we need to use google sheets api. We also have the added 
# advantage of depending on local storage size and not cloud which can be 
# limited to 25gb or 50gb etc. depending on what plan the user is on.
PANTRY_FILE = Path(__file__).resolve().parent / "pantry.csv"
COLUMNS = ["ingredient_name", "quantity", "location", "category", "date_added", "best_by", "notes"]
DATE_COLUMNS = ["date_added", "best_by"]

# This part kind of mirrors what we have been doing through the project in the 
# recipe_scrapping...py file and we just write the initial rows, then loop 
# through everything that is entered in the current file (which in our case 
# will be called on the file session's data entry as named by user_entry) then 
# make sure that special rows that have date-time as the data type is saved as 
# according while the rest is handled in the binary way of if it's empty, 
# ignore, if not, add.
def writing_ingredient_entry(file, filename = PANTRY_FILE):
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(COLUMNS) 
        # Going through what user entered and updating csv!
        for row in file.itertuples(index=False):
            values = []
            for value in row:
                if pd.isna(value):
                    values.append("")
                # Super important to keep it as the elif before we set the else 
                # statement, otherwise it makes it a hassle to process and 
                # convert to date-time object when using as a dataframe later 
                # on.
                elif hasattr(value, "strftime"):
                    values.append(value.strftime("%Y-%m-%d"))
                else:
                    values.append(value)
            writer.writerow(values)
        f.flush()


# FIRST PART MENTIONED ABOVE (LOADING THE CSV): 
def load_pantry():
    if PANTRY_FILE.exists():
        df = pd.read_csv(PANTRY_FILE, dtype=str).fillna("")
    else:
        writing_ingredient_entry(pd.DataFrame(columns=COLUMNS)) # Intialize if 
        # empty and note made
        df = pd.read_csv(PANTRY_FILE, dtype=str).fillna("")
    df = df.reindex(columns=COLUMNS, fill_value="") # I had the error of the 
    # columns not matching a couple times when adding more columns, so this 
    # helps to address that mismatch in the csv file.
    for d in DATE_COLUMNS:
        df[d] = pd.to_datetime(df[d].replace("", None), errors="coerce")
        # DATE_COLUMN may later be changed into an array if I 
    # later decide to implement feature of a chatbot that also allows user to 
    # enter expiry date of food, calculate for fresh produce based on online 
    # data, and push recipe recommendations that promote less waste. Ok i did 
    # change it, but the other feature will be added later on.
    return df
    
def pantry_pattern(pantry_df):
    names = {str(n).strip().lower() for n in pantry_df["ingredient_name"].dropna() if str(n).strip()}
    if not names:
        return None

    # This logic was quite confusing and annoying to implement, but I want to 
    # do two parts: 1) sort by length first so that we would have longer 
    # ingredients matched first (meaning green onion is before onion and olive 
    # oil would be before oil, preventing most errors) 2) strip s's at the end 
    # so plural is not considered
    alternatives = "|".join(re.escape(n) + "s?" for n in sorted(names, key = len, reverse = True)) # checking if raw string has s at end
    return re.compile(rf"\b(?:{alternatives})\b") # Matching to the exact word 
    # or the alternative of matching by longest, and we use \b to make sure 
    # there is no situation like egg is part of egg plant, we want boundary


def ingredient_lines(value):
    # There are a couple of checks here: 1) is this current ingredient line 
    # already a list? most are not, so this is not going to pass most times 2) 
    # is it n/a and we quickly rule out that pattern to prevent issues 3) we 
    # try to parse the json, since that's what we store it as before in 
    # recipe_scraping_graphing.py so it goes through all strings stored inside 
    # the json and then finally and return it as an actual list. so basically 
    # this whole function is used to parse through the json we stored.
    if isinstance(value, (list, tuple)):
        return [str(x) for x in value]
    if pd.isna(value):
        return []
    try:
        parsed = json.loads(value)
        if isinstance(parsed, list):
            return [str(x) for x in parsed]
    except (ValueError, TypeError):
        pass

# This counts the number of matches with pantry, and like always, we first rule 
# out the possibility of the pantry being empty. Otherwise, we do as normal and 
# go through all lines of ingredients as parsed from ingredient_lines then 
# returning the number of ingredients and matches so that user can decide for 
# themselves whether it is worth cooking the said recipe. Though, future 
# implementation will probably also implement sorting by number of missing 
# ingredients rather and its total price rather than this.
def count_matches(value, pattern):
    lines = ingredient_lines(value)
    if pattern is None:
        return 0, len(lines)
    hits = 0
    for line in lines:
        if pattern.search(line.lower()):
            hits += 1
    return hits, len(lines)


# Loading ingredients and key info from recipe_scraping_graphing.py
@st.cache_data
def get_data():
    return loading_ingredient_data()

tab1, tab2, tab3= st.tabs([":bar_chart: Top ingredients by cuisine", ":basket: Pantry ingredients entry", ":clipboard: Recipe selection by cuisine"])

full_recipe_file, ingredients_by_cuisine, recipe_counts, all_cuisine_names = get_data()

# This gets the target cuisine that we want to graph and we are able to 
# extract both the ingredient itself and the counts. The final step is to 
# actuall graph, as mentioned above. I decided to opt for a bar chart as it 
# will best reflect our data since we just want how commonly occuring it 
# is, where, a pie chart will add up to 100% and not contribute to visual 
# significance.
with tab1:
    st.title("AllRecipes Top Ingredients by Cuisine")
    cuisine = st.selectbox("Cuisine", sorted(ingredients_by_cuisine.keys()), key = "tab1_cuisines")
    top_n = st.slider("Number of ingredients", min_value=3, max_value=25, value=10)
    top = ingredients_by_cuisine[cuisine].most_common(top_n)
    names = [ingredient for ingredient, count in top]
    counts = [count for ingredient, count in top]
    fig, ax = plt.subplots(figsize=(15, 5)) 
    ax.bar(names, counts, width=0.8)
    ax.set_xlabel("Ingredient name") # Setting xlabel appropiately
    ax.set_ylabel("Number of recipes containing the ingredient from AllRecipes") # Setting ylabel appropiately
    title = f"Top {top_n} ingredients in {cuisine} recipes"
    ax.set_title(title)
    ax.grid(alpha=0.3) 
    plt.setp(ax.get_xticklabels(), rotation=40, ha="right")
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    st.markdown("""<p style="font-size: 18px;"> Hi user, this is just a work in 
        progress, but as an avid cook, I love to find high quality recipes, but 
        sometmes it is hard with all the constraints of life like time and money. 
        For the first part, I was curious about whether ingredients show up time 
        and time again for certain cuisines, and although this is a small sample 
        size, I hope you enjoy the graphs and find out something about a cuisine 
        you like!</p>""", unsafe_allow_html=True)

# For tab 2 of mise-en-place, we are going to address the bullet point of "Cost 
# estimator that takes info from linked google sheet with available pantry 
# ingredients," 
with tab2:
    st.title("Pantry ingredient entry")
    # This is a vital step for the success of displaying an up-to-date pantry, 
    # and being able to save the dataframe and not having to re-read the csv 
    # file each time will help the efficiency of the website
    if "pantry" not in st.session_state:
        st.session_state.pantry = load_pantry()
        st.session_state.last_saved = st.session_state.pantry.copy()

    # This syntax was not actually that hard, suprisingly, it is just quite 
    # similar to what we did in the first tab, with the exception that i had to 
    # look at documentation for data_editor as it was a little confusing how it 
    # was used, but I quickly got the hang of it and I'm glad that I decided to 
    # pivot away from google sheets and use streamlit instead, it really makes 
    # everything so easy, and it updates very fast as well. HOWEVER, I have to 
    # note that because the app loops through EVERYTHING in the pantry.csv, I 
    # have a worry that the file may get too big and lead to inefficient 
    # reading and writing, therefore I think a future fix could be getting the 
    # index of the rows that actually have different data compared to before 
    # and probably even incorporate things like concurrency, as learned in the 
    # labs.
    user_entry = st.data_editor(st.session_state.pantry,
             num_rows="dynamic", # lets users add and delete rows
             hide_index = True,
             key = "pantry_editor",
             column_config = {
                "ingredient_name": st.column_config.TextColumn(required = True),
                "quantity": st.column_config.TextColumn(),
                "location": st.column_config.SelectboxColumn(
                    options = ["Fridge", "Snack Cupboard", "Freezer", "Regular Cupboard", "Spice Rack"]
                ),
                "category": st.column_config.SelectboxColumn(
                                      options = ["Spices & Herbs", "Condiments & Sauces", "Dry Goods & Grains", "Dairy & Alternative", "Meat & Seafood", "Fresh Produce", "Frozen Food", "Canned Goods", "Others"]
                                ),
                "date_added": st.column_config.DateColumn(format="MM/DD/YYYY"),
                "best_by": st.column_config.DateColumn(format="MM/DD/YYYY"),
                "notes": st.column_config.TextColumn()
             },         
    )

    # This writes the data into the csv if we make any modifications, really 
    # sick stuff made here not going to lie. And it also updates the 
    # session_state data so it is also up to date.
    if not user_entry.equals(st.session_state.last_saved):
        writing_ingredient_entry(user_entry)
        st.session_state.last_saved = user_entry.copy()
        st.toast("Pantry saved")

# For the next implementation, I decided to implement a cost analysis for each 
# recipe. The next step would be to exclude the cost of a recipe by taking into 
# account what is available in the user's pantry. I would imagine a difficulty 
# would be 1) finding accurate source of price so I will limit my price range 
# by using walmart, target and one other recipe, then taking the median price, 
# since mean may inaccurately drag up the score 2) converting the units of 
# everything to a standardized unit, so maybe everything is converted to grams 
# 3) parsing ingredients properly, so, later on, I will be going back to 
# recipe_scraping_graphing.py and add the implementation of combining similar 
# ingredients like scallion and green onions, so we prevent errors further down 
# the line. This is going to be harder than I originally thought
with tab3:
    st.title("Recipe selection by Cuisine")
    cuisine_options =  ["ALL_CUISINES"] + sorted(ingredients_by_cuisine.keys())
    # Adding an option so that users can just get all recipes and sort by 
    # number of ingredients that it matches in their inventory.
    cuisine_selected = st.selectbox("Cuisine", cuisine_options, key = "tab3_cuisines")
    if cuisine_selected == "ALL_CUISINES":
        cuisine_recipes = full_recipe_file.drop_duplicates("recipe_link")
    else:
        cuisine_recipes = full_recipe_file[full_recipe_file["cuisine"] == cuisine_selected]
    st.caption(f"{len(cuisine_recipes)} recipes from AllRecipes")

    # This is in a couple parts of which first, we get apply the pantry_pattern 
    # on the pantry, which is the user_entry session data in tab 2 then we loop 
    # through all rows that are matching (by cuisine, so we don't waste time 
    # and computing power, then we apply it to each row to get their respective 
    # number of matches and total ingredient lines)
    pattern = pantry_pattern(user_entry)  
    matches_list = []
    total_list = []
    for row in cuisine_recipes["ingredients"]:
        hits, total = count_matches(row, pattern)
        matches_list.append(hits)
        total_list.append(total)
    cuisine_recipes = cuisine_recipes.assign(
        matches = matches_list,
        total_ingredients = total_list,
    )


    SORT_OPTIONS = ["Default", "Time", "Alphabetical Order", "Number of "
    "Ingredients Used Up"]
    # All the sorting methods to give user freedom to explore recipes
    sort_selected = st.selectbox("Sort by:", SORT_OPTIONS, key = "cuisine_sorting")
    if sort_selected == "Time":
        cuisine_recipes = cuisine_recipes.sort_values("total_time", na_position="last")
    elif sort_selected == "Number of Ingredients Used Up":
        cuisine_recipes = cuisine_recipes.sort_values("matches", ascending=False)
    elif sort_selected == "Alphabetical Order":
        cuisine_recipes = cuisine_recipes.sort_values("title")
    else:
        pass

    TILES_PER_ROW  = 3
    PER_PAGE = 15
    num_pages = max(1, -(-len(cuisine_recipes) // PER_PAGE))
    # The issue I faced just now was that there are way too many pages on one, 
    # and it all renders on one page, making it hard (i'm assuming) to change 
    # the cuisine type though it may be another issue that I need to figure out.
    # Resets to page 1 if the cuisine type is changed:
    if st.session_state.get("tab3_last_cuisine") != cuisine_selected:
        st.session_state.tab3_page = 1
        st.session_state.tab3_last_cuisine = cuisine_selected

    if st.session_state.get("tab3_sort_selection") != sort_selected:
        st.session_state.tab3_page = 1
        st.session_state.tab3_sort_selection = sort_selected

    # Page selector
    page = st.number_input("Page", min_value=1, max_value=num_pages, key="tab3_page")
    start = (page - 1) * PER_PAGE
    page_recipes = cuisine_recipes.iloc[start : start + PER_PAGE]
    st.caption("Pantry matching is approximate: it looks for your ingredient names in each recipe line, so similar items (e.g. beef vs. beef broth) can be miscounted. User should use this as a guideline, but later implementations will implement stronger matching algorithm.")
    # This loop stayed pretty much the same pre-paging and post-paging because 
    # it just has to change how many values it loops through and we want to 
    # display the key info of each recipe. The logic of the loop was a little 
    # confusing to nail down, but i found that using iloc prevented me needing 
    # to add extra logic of finding the minimum difference between number of 
    # recipes and hence afterwards, we can just pretty easily render in each 
    # column at each row, a specific recipe matching the full_recipe.csv file 
    # in which we scraped key details from. With this done, the next step will 
    # be to match it to the pantry, adding a sorting feature and sorting my 
    # number of ingredients matching.
    for row in range(0, len(page_recipes),TILES_PER_ROW):
        columns = st.columns(TILES_PER_ROW)
        rows_displaying = page_recipes.iloc[row : (row + TILES_PER_ROW)]
        for col, (_, recipe) in zip(columns, rows_displaying.iterrows()):
            with col:
                with st.container(border = True):
                    st.markdown(f"{recipe["title"]}")
                    st.image(recipe['image'])
                    st.write(f"<p style='font-size: 10px;'>{recipe['description']}</p>",
                                                 unsafe_allow_html=True)
                    st.write(f"<p style='font-size: 10px;'>Pantry match: {recipe['matches']} of {recipe['total_ingredients']} ingredients</p>",
                                                unsafe_allow_html=True)
                    st.write(f"<p style='font-size: 10px;'> Time needed(min): {recipe['total_time']}</p>",
                                                 unsafe_allow_html=True)
                    st.write(f"<p style='font-size: 10px;'> Yields: {recipe['yields']}</p>",
                                                 unsafe_allow_html=True)
                    st.link_button("View recipe", recipe["recipe_link"])