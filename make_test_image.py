from PIL import Image, ImageDraw, ImageFont
import os

W, H = 900, 1200
img = Image.new("RGB", (W, H), (245, 240, 225))
d = ImageDraw.Draw(img)

def font(sz, bold=False):
    name = "segoeuib.ttf" if bold else "segoeui.ttf"
    return ImageFont.truetype(f"C:/Windows/Fonts/{name}", sz)

d.rectangle([10, 10, W - 10, H - 10], outline=(30, 30, 30), width=4)
d.text((W // 2, 70), "CRISPY COOKIES", font=font(52, True), fill=(150, 30, 30), anchor="mm")
d.text((W // 2, 130), "Butter Style Biscuits", font=font(28), fill=(60, 60, 60), anchor="mm")
d.text((W // 2, 230), "Net Wt. 250 g", font=font(40, True), fill=(20, 20, 20), anchor="mm")
d.text((W // 2, 300), "MRP ₹ 45.00 (Incl. of all taxes)", font=font(34, True), fill=(20, 20, 20), anchor="mm")
d.text((W // 2, 370), "MFG: 06/2026", font=font(30), fill=(20, 20, 20), anchor="mm")
d.text((W // 2, 420), "Best Before: 12/2026", font=font(30), fill=(20, 20, 20), anchor="mm")
d.text((W // 2, 490), "Made in India", font=font(28, True), fill=(20, 20, 20), anchor="mm")
addr = [
    "Manufactured by:",
    "Acme Foods Pvt. Ltd.",
    "Plot 12, Food Park, MIDC,",
    "Navi Mumbai, Maharashtra 400703",
]
y = 570
for line in addr:
    d.text((W // 2, y), line, font=font(26), fill=(40, 40, 40), anchor="mm")
    y += 38
d.text((W // 2, 760), "Customer Care: 1800-123-4567", font=font(26), fill=(40, 40, 40), anchor="mm")
d.text((W // 2, 805), "care@acmefoods.in", font=font(26), fill=(40, 40, 40), anchor="mm")
d.text((W // 2, 870), "Unit price: ₹ 0.18/g", font=font(26), fill=(40, 40, 40), anchor="mm")
d.text((W // 2, 940), "अपनी राय साझा करें | share your feedback", font=font(24), fill=(90, 60, 20), anchor="mm")
d.text((W // 2, 1010), "10 N × 25 g", font=font(24), fill=(40, 40, 40), anchor="mm")

os.makedirs("dataset", exist_ok=True)
img.save("dataset/_synthetic_test.png")
print("Saved dataset/_synthetic_test.png")
