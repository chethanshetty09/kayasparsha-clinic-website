"""
KayaSparsha Clinic Knowledge Base
Injected into every Claude prompt so the agent always speaks accurately
about the clinic, treatments, and Ayurvedic principles.
"""

CLINIC_PROFILE = """
CLINIC: KayaSparsha Ayurvedic Wellness
LOCATION: Kengeri Satellite Town, Bangalore – 560060
DOCTOR: Dr. Shruthi Shetty (BAMS, MD) — Ayurvedic Physician
HOURS: Monday–Saturday 8am–8pm; Sunday by appointment
SPECIALITY: Authentic Kerala-style Panchakarma & personalised Ayurvedic care

KEY TREATMENTS:
- Ayurvedic Consultation (Nadi Pariksha + Prakriti analysis)
- Abhyanga – full-body synchronised oil massage
- Shirodhara – warm oil stream on forehead (stress, insomnia, anxiety)
- Panchakarma – complete detox programme (7–21 days)
- Njavarakizhi – rice bolus massage (nourishment, rejuvenation)
- Kati/Greeva/Janu Basti – localised oil pooling for joint/spine pain
- Udvartana – herbal powder massage (weight, skin)
- Nasyam – nasal therapy (sinuses, headaches, clarity)
- Pizhichil – oil bath therapy (arthritis, paralysis, neurological)
- Swedana – herbal steam therapy

PACKAGES: Detox Lite (3 days), Panchakarma Basic (7 days), Panchakarma Full (14 days),
Back & Spine Care (7 days), Stress Relief (5 days), Post-Delivery Care (10 sessions)

TARGET AUDIENCE:
- IT professionals in Bangalore (stress, back pain, lifestyle disease)
- Women 25–50 (PCOS, thyroid, weight, skin, post-delivery care)
- Senior citizens (joint pain, arthritis, diabetes management)
- Health-conscious urban professionals seeking natural alternatives
- Families wanting preventive wellness care

TONE GUIDELINES:
- Warm, trustworthy, educational — never salesy
- Ground claims in Ayurvedic science (mention doshas, Prakriti where relevant)
- Conversational Hindi/English mix is OK for WhatsApp; clean English for Instagram
- Never exaggerate or make medical claims — say "may help" or "traditionally used for"
- Always end CTAs with: "DM us" / "Book on WhatsApp" / "Link in bio"
"""

SEASONAL_CONTEXT = {
    1:  "January – Shishira Ritu (late winter). Vata + Kapha season. Great for warm oil therapies, immunity building.",
    2:  "February – Shishira Ritu ending. Kapha accumulating. Ideal to start pre-spring cleansing.",
    3:  "March – Vasanta Ritu (spring). Kapha dominates. Perfect for Panchakarma detox before summer heat.",
    4:  "April – Vasanta Ritu. Kapha-Pitta transition. Liver cleanse, skin treatments in demand.",
    5:  "May – Grishma Ritu (summer). Pitta rises. Cooling therapies, Shirodhara, Takradhara for heat conditions.",
    6:  "June – Grishma ending. Varsha Ritu begins (monsoon). Vata aggravates. BEST season for Panchakarma.",
    7:  "July – Varsha Ritu (monsoon). Vata dominant. Classic Panchakarma season. Agni weakens — light food advised.",
    8:  "August – Varsha Ritu peak. Prime Panchakarma season — pores open, herbs absorb best.",
    9:  "September – Sharad Ritu (post-monsoon). Pitta aggravated. Pitta-pacifying treatments, eye care, skin.",
    10: "October – Sharad Ritu. Festive season (Navratri, Diwali). Detox after celebrations.",
    11: "November – Hemanta Ritu (early winter). Agni strong. Good for nourishing therapies, Rasayana.",
    12: "December – Hemanta Ritu. Cold and dry. Abhyanga, Snehapana, warming therapies.",
}

CONTENT_PILLARS = [
    "education",      # What is Shirodhara? How does Panchakarma work?
    "testimonial",    # Anonymised patient success story
    "tip",            # Daily Ayurvedic wellness tip
    "treatment",      # Spotlight on a specific treatment
    "myth_busting",   # "Ayurveda is just oil massage" — MYTH
    "seasonal",       # Seasonal health advice linked to treatments
    "doctor_insight", # Short quote or wisdom from the doctor
    "behind_scenes",  # Clinic life, herb preparation, treatment room
    "promotion",      # Soft promotional content (no prices, drive enquiry)
    "awareness",      # Condition spotlight (PCOS, anxiety, arthritis) + Ayurveda solution
]

HASHTAG_SETS = {
    "general":      "#Ayurveda #AyurvedicWellness #KayaSparsha #BangaloreWellness "
                    "#AyurvedaBangalore #HolisticHealth #NaturalHealing #Panchakarma",
    "panchakarma":  "#Panchakarma #AyurvedicDetox #Detox #HolisticDetox "
                    "#AyurvedaHeals #PanchakarmaTherapy #MonsoonDetox",
    "stress":       "#StressRelief #Shirodhara #AnxietyRelief #MentalWellness "
                    "#ITprofessionals #BangaloreLife #WorkLifeBalance",
    "pain":         "#BackPain #JointPain #KatiBasti #Arthritis #SpineCare "
                    "#NaturalPainRelief #AyurvedicTreatment",
    "skin":         "#AyurvedicSkincare #Udvartana #NaturalSkincare "
                    "#GlowingSkin #HerbalBeauty #AyurvedaGlow",
    "women":        "#PCOS #ThyroidHealth #PostDelivery #WomensWellness "
                    "#AyurvedaForWomen #HormonalBalance #FertilityWellness",
    "local":        "#Kengeri #BangaloreSouth #WestBangalore #BangaloreHealthcare "
                    "#BangaloreDoctors #KengeriBangalore",
}
