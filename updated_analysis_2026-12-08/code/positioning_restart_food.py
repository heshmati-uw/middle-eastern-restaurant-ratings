"""Food-business screen shared by the raw census and candidate reducer."""
import re
FOOD=re.compile(r'restaurant|cafe|café|coffee shop|tea house|ice cream|gelato|frozen yogurt|bakery|patisserie|pastry|dough?nut|bagel|\bdeli(?:catessen)?\b|sandwich|pizza|hamburger|hot dog|barbecue|grill|bistro|\bdiner\b|cafeteria|food truck|takeout|meal takeaway|caterer|catering|food court|grocery|supermarket|food market|confectionery|candy store|chocolate|juice|smoothie|dessert|breakfast|brunch|seafood market|butcher|meat market|fish store|cheese shop|snack bar|gastropub|steak house|(?:kebab|kabob|kabab) shop|cake shop|cupcake shop|cookie shop|convenience store|health food store|food store',re.I)
NONFOOD=re.compile(r'equipment|furniture|restaurant supply|bakery supply|barbecue supply|^grill store$|^delivery service$|^bed\s*(?:&|and)\s*breakfast$|^hotel$|^motel$|^resort hotel$',re.I)
MIXED={'bar','pub','lounge','hookah bar','market','african goods store'}
def is_food_general(primary,cats,name):
 if NONFOOD.search(primary):return False
 if FOOD.search(primary):return True
 if primary.casefold() in MIXED and any(FOOD.search(c) and not NONFOOD.search(c) for c in cats):return True
 if primary.casefold() in {'market','african goods store'} and re.search(r'grocery|meat|food',name,re.I):return True
 return False

RESTAURANT=re.compile(r'\brestaurants?\b|^(?:diner|bistro|steak house|grill|bar\s*(?:&|and)\s*grill|(?:kebab|kabob|kabab) shop)$',re.I)
def is_food(primary,cats,name):
 """Compatibility name: the current user-approved gate is restaurants only."""
 return bool(RESTAURANT.search(primary)) and not bool(NONFOOD.search(primary))
