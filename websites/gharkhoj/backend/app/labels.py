"""Hindi display labels for coded values. The UI shows these; the API returns both."""

PROPERTY_TYPE = {
    "flat": "फ़्लैट",
    "builder_floor": "बिल्डर फ़्लोर",
    "independent_house": "स्वतंत्र मकान",
    "villa": "विला",
    "pg": "पीजी",
}
FURNISHING = {"furnished": "पूरी तरह फ़र्निश्ड", "semi": "सेमी-फ़र्निश्ड", "unfurnished": "बिना फ़र्निचर"}
FACING = {
    "east": "पूर्व मुखी",
    "west": "पश्चिम मुखी",
    "north": "उत्तर मुखी",
    "south": "दक्षिण मुखी",
    "north_east": "उत्तर-पूर्व मुखी",
    "north_west": "उत्तर-पश्चिम मुखी",
    "south_east": "दक्षिण-पूर्व मुखी",
    "south_west": "दक्षिण-पश्चिम मुखी",
}
TENANT = {"family": "केवल परिवार", "bachelors": "केवल बैचलर", "any": "कोई भी"}
PG_FOR = {"women": "महिलाओं के लिए", "men": "पुरुषों के लिए", "any": "सभी के लिए"}
PARKING = {"car": "कार पार्किंग", "bike": "केवल बाइक पार्किंग", "none": "पार्किंग नहीं"}
POSTED_BY = {"owner": "मालिक", "agent": "एजेंट", "builder": "बिल्डर"}
SLOT = {"morning": "सुबह (9-12)", "afternoon": "दोपहर (12-4)", "evening": "शाम (4-7)"}


def floor_hi(floor: int, total: int) -> str:
    words = {1: "पहली", 2: "दूसरी", 3: "तीसरी", 4: "चौथी", 6: "छठी"}
    f = "भूतल" if floor == 0 else f"{words.get(floor, f'{floor}वीं')} मंज़िल"
    return f"{f} ({total} में से)"


def inr(n: int) -> str:
    """Indian digit grouping: 1250000 -> '₹12,50,000'."""
    s = str(int(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return "₹" + s
