"""Public career boards. Categories describe the employer, not the client."""
CONSULTING="Conseil et agences"
GROUP="Grands groupes"
PRODUCT="Entreprises et éditeurs"
# Name, public board, identifier, sector, employer segment (editorial).
BOARDS=[
    ("Accor","smartrecruiters_targeted","Accor","Hôtellerie",GROUP),
    ("Ubisoft","smartrecruiters_targeted","Ubisoft2","Jeux vidéo",GROUP),
    ("Decathlon","smartrecruiters_targeted","Decathlon","Distribution",GROUP),
    ("Bosch","smartrecruiters_targeted","BoschGroup","Industrie",GROUP),
    ("Visa","smartrecruiters_targeted","Visa","Paiement",GROUP),
    ("H&M","smartrecruiters_targeted","HMGroup","Distribution",GROUP),
    ("IKEA","smartrecruiters_targeted","InterIKEAGroup","Distribution",GROUP),
    ("Sopra Steria","smartrecruiters_targeted","SopraSteria1","Services numériques",CONSULTING),
    ("Airbnb","market_greenhouse","airbnb","Voyage",GROUP),
    ("Stripe","market_greenhouse","stripe","Paiement",GROUP),
    ("Deliveroo","market_greenhouse","deliveroo","Livraison",PRODUCT),
    ("Figma","market_greenhouse","figma","Logiciels",PRODUCT),
    ("Datadog","market_greenhouse","datadog","Logiciels",PRODUCT),
    ("Doctolib","market_greenhouse","doctolib","Santé",PRODUCT),
    ("Qonto","lever","qonto","Finance",PRODUCT),
    ("BlaBlaCar","lever","blablacar","Mobilité",PRODUCT),
    ("Back Market","lever","backmarket","Commerce en ligne",PRODUCT),
    ("Deezer","smartrecruiters_targeted","Deezer","Médias",PRODUCT),
    ("Adyen","market_greenhouse","adyen","Paiement",PRODUCT),
    ("Booking.com","market_greenhouse","bookingcom","Voyage",GROUP),
]
SEGMENTS={name:(kind,sector) for name,_,_,sector,kind in BOARDS}
SEGMENTS.update({"Coface":(GROUP,"Assurance"),"EcoVadis":(PRODUCT,"Services B2B"),
                 "Dashlane":(PRODUCT,"Logiciels"),"Contentsquare":(PRODUCT,"Logiciels"),
                 "Equativ":(PRODUCT,"Publicité")})
for name in ("Artefact","fifty-five","Converteo","Keyrus","Hubvisory","NEXTON","Talan","VO2 Group",
             "Hub’Sales","UX-Republic","Ekimetrics","Sia (France)","Niji","Cosmo5 / Labelium","CITECH","Inetum"):
    SEGMENTS[name]=(CONSULTING,"Conseil et services numériques")


def segment(name):
    return SEGMENTS.get(name,("Non classé","Non classé"))
