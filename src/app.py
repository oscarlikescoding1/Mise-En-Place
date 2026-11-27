# IMPORTING THE LIBRARIES:
import matplotlib.pyplot as plt
import streamlit as st
from recipe_scraping_graphing import loading_ingredient_data


# Loading ingredients and key info from recipe_scraping_graphing.py
@st.cache_data
def get_data():
    return loading_ingredient_data()


ingredients_by_cuisine, recipe_counts, all_cuisine_names = get_data()
st.title("AllRecipes Top Ingredients by Cuisine")

cuisine = st.selectbox("Cuisine", sorted(ingredients_by_cuisine.keys()))
top_n = st.slider("Number of ingredients", min_value=3, max_value=25, value=10)

top = ingredients_by_cuisine[cuisine].most_common(top_n)
names = [ingredient for ingredient, count in top]
counts = [count for ingredient, count in top]

# This gets the target cuisine that we want to graph and we are able to 
# extract both the ingredient itself and the counts. The final step is to 
# actuall graph, as mentioned above. I decided to opt for a bar chart as it 
# will best reflect our data since we just want how commonly occuring it 
# is, where, a pie chart will add up to 100% and not contribute to visual 
# significance.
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