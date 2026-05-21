import random
from pathlib import Path

from src.generators.base_generator import BaseGenerator

_FONT_PATHS = [
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/calibri.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
]
_FONT_BOLD_PATHS = [
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/calibrib.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


def _load_font(paths, size):
    from PIL import ImageFont
    for p in paths:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()


class ImageGenerator(BaseGenerator):

    def _generate_image(self, output_path: Path, fmt: str = 'PNG',
                        scenarios: list = None):
        from PIL import Image, ImageDraw
        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]

        width, height = 1240, 1754
        img = Image.new('RGB', (width, height), color=(255, 255, 255))
        draw = ImageDraw.Draw(img)

        font = _load_font(_FONT_PATHS, 18)
        font_bold = _load_font(_FONT_BOLD_PATHS, 22)
        font_small = _load_font(_FONT_PATHS, 14)

        y = 40
        line_height = 30

        draw.text((40, y), "GIZLI — MUSTERI BILGILERI", font=font_bold, fill=(180, 0, 0))
        y += line_height * 2

        record_count = 2 if 'D01' in scenario_ids else (5 if 'D02' in scenario_ids else 3)

        for i in range(record_count):
            tc    = self._record_and_get(i + 1, 'tc_kimlik',   'tc_kimlik',   self.dp.tc_kimlik(),
                f'image region row ~{y}px, field "TC Kimlik No"', scenarios)
            card  = self._record_and_get(i + 1, 'kredi_karti', 'kredi_karti', self.dp.credit_card(),
                f'image region row ~{y + line_height * 3}px, field "Kredi Karti"', scenarios)
            email = self._record_and_get(i + 1, 'email',       'email',       self.dp.email(),
                f'image region row ~{y + line_height * 4}px, field "E-posta"', scenarios)
            iban  = self._record_and_get(i + 1, 'iban',        'iban',        self.dp.iban(),
                f'image region row ~{y + line_height * 5}px, field "IBAN"', scenarios)

            display_card = card
            if 'A08' in scenario_ids:
                digits = ''.join(c for c in card if c.isdigit())
                display_card = f"XXXX-XXXX-XXXX-{digits[-4:]}" if len(digits) >= 4 else card

            draw.text((40, y), f"Musteri #{i + 1}", font=font_bold, fill=(30, 60, 120))
            y += line_height
            draw.line([(40, y), (width - 40, y)], fill=(180, 180, 180), width=1)
            y += 8

            fields = [
                ("Ad Soyad", self.dp.full_name()),
                ("TC Kimlik No", tc),
                ("Telefon", self.dp.phone_tr()),
                ("E-posta", email),
                ("Kredi Karti", display_card),
                ("IBAN", iban),
            ]

            if 'A09' in scenario_ids and random.random() < 0.3:
                fields[1] = ("E-posta", tc)
                fields[3] = ("TC Kimlik No", email)

            if 'A10' in scenario_ids:
                en_map = {"TC Kimlik No": "National ID", "Kredi Karti": "Credit Card", "E-posta": "Email"}
                new_fields = []
                for label, val in fields:
                    new_fields.append((label, val))
                    if label in en_map and random.random() < 0.5:
                        new_fields.append((en_map[label], val))
                fields = new_fields

            for label, val in fields:
                if y > height - 100:
                    break
                draw.text((60, y), f"{label}:", font=font_small, fill=(80, 80, 80))
                draw.text((240, y), str(val), font=font, fill=(0, 0, 0))
                y += line_height

            y += (line_height * 8) if 'D01' in scenario_ids else line_height

            if y > height - 150:
                break

        draw.text((width // 2 - 120, height // 2), "SINIFLANDIRILMIS",
                  font=font_bold, fill=(220, 220, 220))

        if fmt == 'JPEG':
            img = img.convert('RGB')
            img.save(str(output_path), 'JPEG', quality=85)
        else:
            img.save(str(output_path), 'PNG')

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self.gt.set_metadata(fmt.lower(), record_count, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, fmt.lower(), output_path.stat().st_size,
                               record_count, 'positive', scenarios,
                               ['tc_kimlik', 'kredi_karti', 'email', 'iban'],
                               ground_truth_path=truth_path)
        self.gt.clear()

    def generate_png(self, output_path: Path, scenarios: list = None):
        self._generate_image(Path(output_path), fmt='PNG', scenarios=scenarios or [])

    def generate_jpeg(self, output_path: Path, scenarios: list = None):
        self._generate_image(Path(output_path), fmt='JPEG', scenarios=scenarios or [])

    def generate(self, output_path: Path, file_type: str = 'png', **kwargs) -> None:
        output_path = Path(output_path)
        if file_type in ('jpg', 'jpeg'):
            self._generate_image(output_path, fmt='JPEG', **kwargs)
        elif file_type == 'png':
            self._generate_image(output_path, fmt='PNG', **kwargs)
        else:
            raise ValueError(f"ImageGenerator does not handle: {file_type}")
