# IMPORTING THE LIBRARIES:
import matplotlib.pyplot as plt
import streamlit as st
import csv
from recipe_scraping_graphing import loading_ingredient_data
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
    

# Loading ingredients and key info from recipe_scraping_graphing.py
@st.cache_data
def get_data():
    return loading_ingredient_data()

tab1, tab2= st.tabs([":bar_chart: Top ingredients by cuisine", ":basket: Pantry ingredients entry"])

ingredients_by_cuisine, recipe_counts, all_cuisine_names = get_data()

# This gets the target cuisine that we want to graph and we are able to 
# extract both the ingredient itself and the counts. The final step is to 
# actuall graph, as mentioned above. I decided to opt for a bar chart as it 
# will best reflect our data since we just want how commonly occuring it 
# is, where, a pie chart will add up to 100% and not contribute to visual 
# significance.
with tab1:
    st.title("AllRecipes Top Ingredients by Cuisine")
    cuisine = st.selectbox("Cuisine", sorted(ingredients_by_cuisine.keys()))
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
             num_rows="dynamic",          # lets users add and delete rows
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