# Fictional local picture and a blank example, drawn at double resolution.
source /src/tests/states/notice-helpers.sh
python3 - <<'PY'
from PIL import Image, ImageDraw, ImageFont
def line(x, y, words, color="#1b232c", font="SansMono", size=12):
    draw.text((2*x, 2*y), words, fill=color, font=ImageFont.truetype("DejaVu"+font+".ttf", size*2))
image = Image.new("RGB", (1120, 660), "#232b35")
draw = ImageDraw.Draw(image)
line(24, 23, "~ cat devices.txt", "#93c8f9")
line(24, 44, "pi-lab", "#dbe1e8")
line(24, 66, "studio", "#dbe1e8")
line(88, 44, "192.0.2.44     up    02:00:00:7c:19:e2", "#dbe1e8")
line(88, 66, "192.0.2.60     up", "#dbe1e8")
draw.rounded_rectangle((48,276,1072,612), 16, fill="#f2f4f6")
line(42, 158, "Printer access", font="Sans-Bold", size=13)
line(42, 187, "To", font="Sans")
line(63, 187, "nadia@example.org")
line(42, 223, "The token is", font="Sans")
line(121, 223, "tk_9fQ2rL8mW3aZ6vP4")
line(264, 223, ", until Friday.", font="Sans")
image.save("/tmp/printer.png")
draw.rectangle((0,0,1120,660), fill="#f2f4f6")
line(30, 25, "What to pack", font="Sans-Bold", size=15)
line(30, 60, "Two cables, the small screwdriver, and the spare stick.", font="Sans")
line(30, 88, "Ring the bell twice. Ask for the third floor.", font="Sans")
image.save("/tmp/plain.png")
PY
notice_capture X8.7
