CROP_GROUPS = (

    ("Cereals", (
        "Rice",
        "Wheat",
        "Maize",
        "Jowar",
        "Bajra",
        "Ragi",
        "Barley",
    )),

    ("Pulses", (
        "Chickpea",
        "Tur",
        "Moong",
        "Urad",
        "Lentil",
        "Peas",
    )),

    ("Oilseeds", (
        "Soybean",
        "Groundnut",
        "Mustard",
        "Sunflower",
        "Sesame",
        "Safflower",
        "Castor",
    )),

    ("Commercial Crops", (
        "Cotton",
        "Sugarcane",
        "Tobacco",
        "Jute",
    )),

    ("Vegetables", (
        "Onion",
        "Potato",
        "Tomato",
        "Brinjal",
        "Chilli",
        "Cabbage",
        "Cauliflower",
        "Okra",
        "Cucumber",
        "Carrot",
        "Garlic",
    )),

    ("Fruits", (
        "Banana",
        "Mango",
        "Grapes",
        "Pomegranate",
        "Papaya",
        "Guava",
        "Orange",
        "Watermelon",
        "Muskmelon",
    )),

    ("Spices", (
        "Turmeric",
        "Ginger",
        "Coriander",
        "Cumin",
    )),

)


def get_crop_choices(current_crop=""):

    choices = [("", "Select Crop")]

    available_crops = set()

    for group, crops in CROP_GROUPS:

        choices.append(
            (group, [(crop, crop) for crop in crops])
        )

        available_crops.update(crops)

    if current_crop and current_crop not in available_crops:

        choices.append(
            (current_crop, current_crop)
        )

    return choices
# Compatibility with existing Farmer and Buyer forms

CROPS = sorted(

    {
        crop
        for group, crops in CROP_GROUPS
        for crop in crops
    },

    key=str.lower

)