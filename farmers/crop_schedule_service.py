from datetime import timedelta

from django.core.exceptions import ValidationError

from .models import CropSeason, FarmCalendarTask

from django.db import transaction

from django.core import signing
Activity = FarmCalendarTask.ActivityType


CROP_GROWTH_STAGES = {

    "rice": [
        "Seedling establishment",
        "Tillering and crop development",
        "Panicle development and grain filling",
    ],

    "wheat": [
        "Seedling establishment",
        "Tillering and stem development",
        "Ear development and grain filling",
    ],

    "maize": [
        "Seedling and leaf development",
        "Tasseling and silking inspection",
        "Cob development and grain filling",
    ],

    "soybean": [
        "Seedling and vegetative development",
        "Flowering inspection",
        "Pod development and seed filling",
    ],

    "chickpea": [
        "Vegetative development",
        "Flowering inspection",
        "Pod development",
    ],

    "cotton": [
        "Vegetative development",
        "Flower and square inspection",
        "Boll development",
    ],

    "sugarcane": [
        "Germination and establishment",
        "Tillering and cane development",
        "Maturity inspection",
    ],

    "onion": [
        "Establishment and leaf development",
        "Bulb development",
        "Bulb maturity inspection",
    ],

    "potato": [
        "Emergence and leaf development",
        "Tuber development",
        "Tuber maturity inspection",
    ],

    "tomato": [
        "Plant establishment",
        "Flowering and fruit setting",
        "Fruit development and maturity",
    ],

}


DEFAULT_GROWTH_STAGES = [

    "Early crop growth",

    "Mid-season crop inspection",

    "Late-season crop development",

]


def build_crop_schedule(

    season,

    preparation_days=14,

    reminder_days=1

):

    if season.status not in [

        CropSeason.Status.PLANNED,

        CropSeason.Status.GROWING

    ]:

        raise ValidationError(

            "Select a planned or growing crop season."

        )

    if (

        not season.sowing_date

        or not season.expected_harvest_date

    ):

        raise ValidationError(

            "Sowing and expected harvest dates are required."

        )

    sowing_date = season.sowing_date

    harvest_date = season.expected_harvest_date

    duration = (harvest_date - sowing_date).days

    if duration <= 0:

        raise ValidationError(

            "Expected harvest must be after sowing."

        )

    if not 1 <= preparation_days <= 90:

        raise ValidationError(

            "Preparation period must be between 1 and 90 days."

        )

    if not 0 <= reminder_days <= 30:

        raise ValidationError(

            "Reminder period must be between 0 and 30 days."

        )

    crop_name = season.crop_name.strip().lower()

    stages = CROP_GROWTH_STAGES.get(

        crop_name,

        DEFAULT_GROWTH_STAGES

    )

    schedule = []


    def review_date(percent):

        return sowing_date + timedelta(

            days=(duration * percent) // 100

        )


    def add_task(

        key,

        title,

        activity_type,

        scheduled_date,

        notes="",

        milestone=False

    ):

        schedule.append({

            "key": key,

            "title": title,

            "activity_type": activity_type,

            "scheduled_date": scheduled_date,

            "reminder_date": (

                None

                if milestone

                else scheduled_date - timedelta(

                    days=reminder_days

                )

            ),

            "notes": notes,

            "milestone": milestone,

        })


    # 1. Soil testing

    add_task(

        "soil_testing",

        "Review Soil Test Requirements",

        Activity.SOIL_TESTING,

        sowing_date - timedelta(

            days=preparation_days

        ),

        "Review soil condition and arrange testing if required."

    )


    # 2. Land preparation

    add_task(

        "land_preparation",

        "Land Preparation",

        Activity.LAND_PREPARATION,

        sowing_date - timedelta(

            days=max(1, preparation_days // 2)

        ),

        "Check field preparation, drainage and readiness."

    )


    # 3. Seed preparation

    add_task(

        "seed_preparation",

        "Seed and Planting Material Preparation",

        Activity.OTHER,

        sowing_date - timedelta(days=1),

        "Check seed quality, variety and planting materials."

    )


    # 4. Sowing milestone

    add_task(

        "sowing",

        "Sowing / Plantation",

        Activity.SOWING,

        sowing_date,

        milestone=True

    )


    # 5. Early growth inspection

    add_task(

        "early_growth",

        f"Inspect: {stages[0]}",

        Activity.CROP_INSPECTION,

        review_date(15),

        "Observe the actual growth stage and crop condition."

    )


    # 6. Fertilizer review

    add_task(

        "fertilizer_review",

        "Fertilizer and Nutrient Requirements Review",

        Activity.CROP_INSPECTION,

        review_date(20),

        "Review soil test results and crop nutrient needs "
        "before planning any fertilizer application."

    )


    # 7. Irrigation review

    add_task(

        "irrigation_review",

        "Irrigation Requirements Review",

        Activity.IRRIGATION,

        review_date(25),

        "Check soil moisture, rainfall and crop water needs."

    )


    # 8. Weed management

    add_task(

        "weed_review",

        "Weed Management Review",

        Activity.WEED_CONTROL,

        review_date(30),

        "Inspect weed growth and decide suitable management."

    )


    # 9. Pest and disease monitoring

    add_task(

        "pest_review",

        "Pest and Disease Inspection",

        Activity.PESTICIDE_SPRAY,

        review_date(40),

        "Inspect the crop and review whether treatment "
        "is necessary. This is not an instruction to spray."

    )


    # 10. Middle growth stage

    add_task(

        "middle_growth",

        f"Inspect: {stages[1]}",

        Activity.CROP_INSPECTION,

        review_date(50),

        "Record the actual crop development stage."

    )


    # 11. Second nutrient review

    add_task(

        "second_nutrient_review",

        "Follow-up Nutrient Review",

        Activity.CROP_INSPECTION,

        review_date(60),

        "Inspect nutrient deficiency symptoms and "
        "review the existing fertilizer plan."

    )


    # 12. Second pest inspection

    add_task(

        "second_pest_review",

        "Follow-up Pest and Disease Inspection",

        Activity.PESTICIDE_SPRAY,

        review_date(70),

        "Review pest pressure and whether protection "
        "measures are needed."

    )


    # 13. Late growth stage

    add_task(

        "late_growth",

        f"Inspect: {stages[2]}",

        Activity.CROP_INSPECTION,

        review_date(80),

        "Check crop development and maturity."

    )


    # 14. Harvest preparation

    add_task(

        "harvest_preparation",

        "Harvest Preparation",

        Activity.HARVESTING,

        review_date(90),

        "Check crop maturity, labour, equipment and storage."

    )


    # 15. Expected harvest milestone

    add_task(

        "expected_harvest",

        "Expected Harvest",

        Activity.HARVESTING,

        harvest_date,

        milestone=True

    )


    return sorted(

        schedule,

        key=lambda task: task["scheduled_date"]

    )

PREVIEW_SALT = "farmers.crop_schedule.preview"


def get_schedule_preview_data(

    season,

    preparation_days,

    reminder_days

):

    return {

        "farmer": season.farmer_id,

        "season": season.pk,

        "crop_name": season.crop_name,

        "variety": season.variety,

        "status": season.status,

        "sowing_date": season.sowing_date.isoformat(),

        "harvest_date": season.expected_harvest_date.isoformat(),

        "preparation_days": preparation_days,

        "reminder_days": reminder_days,

    }


def create_schedule_preview_token(

    season,

    preparation_days,

    reminder_days

):

    return signing.dumps(

        get_schedule_preview_data(

            season,

            preparation_days,

            reminder_days

        ),

        salt=PREVIEW_SALT

    )


@transaction.atomic
def save_crop_schedule(

    farmer,

    season_id,

    preparation_days,

    reminder_days,

    preview_token

):

    season = CropSeason.objects.select_for_update().filter(

        pk=season_id,

        farmer=farmer

    ).first()

    if season is None:

        raise ValidationError(

            "Invalid crop season."

        )

    schedule = build_crop_schedule(

        season,

        preparation_days=preparation_days,

        reminder_days=reminder_days

    )

    try:

        confirmed_data = signing.loads(

            preview_token,

            salt=PREVIEW_SALT,

            max_age=1800

        )

    except signing.BadSignature:

        raise ValidationError(

            "Schedule preview has expired. "
            "Please generate the schedule again."

        )

    current_data = get_schedule_preview_data(

        season,

        preparation_days,

        reminder_days

    )

    if confirmed_data != current_data:

        raise ValidationError(

            "Crop schedule details have changed. "
            "Please generate the schedule again."

        )

    created_count = 0

    existing_count = 0

    for item in schedule:

        # Sowing and harvest milestones already exist
        # in the Crop Season calendar.

        if item["milestone"]:

            continue

        task, created = FarmCalendarTask.objects.get_or_create(

            crop_season=season,

            generation_key=item["key"],

            defaults={

                "farmer": farmer,

                "title": item["title"],

                "activity_type": item["activity_type"],

                "scheduled_date": item["scheduled_date"],

                "reminder_date": item["reminder_date"],

                "notes": item["notes"],

                "status": FarmCalendarTask.Status.PENDING,

            }

        )

        if created:

            created_count += 1

        else:

            existing_count += 1

    return created_count, existing_count, schedule