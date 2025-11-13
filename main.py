import gradio as gr
from PIL import Image, ImageDraw, ImageFont
import os
import platform
import numpy as np
import requests
from io import BytesIO
import zipfile
from datetime import datetime

downloaded_fonts = {}

def download_google_font(font_name, font_weight="400"):
    try:
        google_fonts = {
            "Roboto": f"https://github.com/google/roboto/raw/main/src/hinted/Roboto-{font_weight}.ttf",
            "Open Sans": f"https://github.com/googlefonts/opensans/raw/main/fonts/ttf/OpenSans-{font_weight}.ttf",
            "Lato": f"https://github.com/googlefonts/lato/raw/main/fonts/Lato-{font_weight}.ttf",
            "Montserrat": f"https://github.com/JulietaUla/Montserrat/raw/master/fonts/ttf/Montserrat-{font_weight}.ttf",
            "Poppins": f"https://github.com/itfoundry/Poppins/raw/master/products/Poppins-{font_weight}.ttf",
            "Impact": "https://github.com/ArtifexSoftware/urw-base35-fonts/raw/master/fonts/NimbusSanL-Bold.otf",
        }

        if font_name not in downloaded_fonts:
            if font_name in google_fonts:
                response = requests.get(google_fonts[font_name], timeout=10)
                if response.status_code == 200:
                    downloaded_fonts[font_name] = BytesIO(response.content)
                    return downloaded_fonts[font_name]
        else:
            downloaded_fonts[font_name].seek(0)
            return downloaded_fonts[font_name]
    except Exception as e:
        print(f"Error downloading {font_name}: {e}")

    return None

def load_font(font_name="Impact", size=40):
    try:
        font_buffer = download_google_font(font_name, "Bold" if font_name == "Impact" else "Regular")
        if font_buffer:
            return ImageFont.truetype(font_buffer, int(size))
    except Exception as e:
        print(f"Google Fonts error: {e}")

    system = platform.system()
    font_paths = {
        "Windows": {
            "Impact": "C:\\Windows\\Fonts\\impact.ttf",
            "Arial": "C:\\Windows\\Fonts\\arial.ttf",
            "Comic Sans MS": "C:\\Windows\\Fonts\\comic.ttf",
        },
        "Linux": {
            "Impact": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "Arial": "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        },
        "Darwin": {
            "Impact": "/System/Library/Fonts/Supplemental/Impact.ttf",
            "Arial": "/System/Library/Fonts/Supplemental/Arial.ttf",
        }
    }

    try:
        path = font_paths.get(system, {}).get(font_name)
        if path and os.path.exists(path):
            return ImageFont.truetype(path, int(size))
    except Exception as e:
        print(f"System font error: {e}")

    try:
        return ImageFont.load_default()
    except:
        return ImageFont.load_default()

def parse_color(c):
    if isinstance(c, str):
        if c.startswith("rgba"):
            nums = [float(x) for x in c.replace("rgba(", "").replace(")", "").replace(" ", "").split(",")]
            return (int(nums[0]), int(nums[1]), int(nums[2]))
        elif c.startswith("rgb"):
            nums = [float(x) for x in c.replace("rgb(", "").replace(")", "").replace(" ", "").split(",")]
            return (int(nums[0]), int(nums[1]), int(nums[2]))
        elif c.startswith("#"):
            return c
    return (255, 255, 255)

def draw_multiline_centered(draw, text, y, font, width, height, fill="white", stroke_fill="black", stroke_width=2):
    lines = text.split("\n")
    line_height = font.getbbox("A")[3] + 5
    current_y = y

    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        w = bbox[2] - bbox[0]
        x = (width - w) / 2

        for ox in [-stroke_width, 0, stroke_width]:
            for oy in [-stroke_width, 0, stroke_width]:
                if ox != 0 or oy != 0:
                    draw.text((x + ox, current_y + oy), line, font=font, fill=stroke_fill)

        draw.text((x, current_y), line, font=font, fill=fill)
        current_y += line_height

    return current_y

def process_single_image(image, top_text, bottom_text, font_size, color, font_name, top_y, bottom_y):
    if image is None:
        return None

    color = parse_color(color)

    if isinstance(image, np.ndarray):
        image = Image.fromarray(image)
    elif isinstance(image, str):
        image = Image.open(image)
    elif not isinstance(image, Image.Image):
        return None

    if image.mode != "RGBA":
        image = image.convert("RGBA")

    draw = ImageDraw.Draw(image)
    font = load_font(font_name, int(font_size))
    width, height = image.size

    if top_text:
        draw_multiline_centered(
            draw,
            top_text.upper(),
            int(top_y),
            font,
            width,
            height,
            fill=color,
            stroke_fill="black",
            stroke_width=3
        )

    if bottom_text:
        lines = bottom_text.split("\n")
        line_height = font.getbbox("A")[3] + 5
        total_height = len(lines) * line_height
        start_y = height - int(bottom_y) - total_height

        draw_multiline_centered(
            draw,
            bottom_text.upper(),
            start_y,
            font,
            width,
            height,
            fill=color,
            stroke_fill="black",
            stroke_width=3
        )

    return image

def generate_single_meme(image, top_text, bottom_text, font_size, color, font_name, top_y, bottom_y):
    return process_single_image(image, top_text, bottom_text, font_size, color, font_name, top_y, bottom_y)

def save_single_meme(image, filename):
    if image is None:
        return None

    save_path = f"{filename}.png"
    image.save(save_path, format="PNG")
    return f"Gambar disimpan sebagai {save_path}"

def generate_batch_memes(files, top_text, bottom_text, font_size, color, font_name, top_y, bottom_y):
    if not files:
        return [], "Tidak ada file yang diupload!"

    results = []
    output_dir = f"batch_memes_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    os.makedirs(output_dir, exist_ok=True)

    # Handle both list of files and single file
    if not isinstance(files, list):
        files = [files]

    for i, file in enumerate(files):
        try:
            # Get file path - handle different formats
            if isinstance(file, str):
                file_path = file
            elif hasattr(file, 'name'):
                file_path = file.name
            else:
                continue

            # Process image
            meme = process_single_image(
                file_path,
                top_text,
                bottom_text,
                font_size,
                color,
                font_name,
                top_y,
                bottom_y
            )

            if meme:
                output_path = os.path.join(output_dir, f"meme_{i+1}.png")
                meme.save(output_path, format="PNG")
                results.append(output_path)
        except Exception as e:
            print(f"Error processing file {i+1}: {e}")
            continue

    if results:
        zip_path = f"{output_dir}.zip"
        with zipfile.ZipFile(zip_path, 'w') as zipf:
            for file in results:
                zipf.write(file, os.path.basename(file))

        status = f"Berhasil generate {len(results)} meme!\nFolder: {output_dir}\nZIP: {zip_path}"
        return results, status
    else:
        return [], "Gagal generate meme!"

with gr.Blocks(title="Meme Generator") as demo:
    gr.Markdown("# Meme Generator\n### Pilih mode: Single (1 gambar) atau Batch (multiple gambar)")

    with gr.Tabs():
        # TAB 1: SINGLE MODE
        with gr.Tab("Single Mode"):
            gr.Markdown("### Generate 1 meme dengan preview langsung")

            with gr.Row():
                with gr.Column():
                    single_image = gr.Image(type="filepath", label="Upload Gambar")
                    single_top = gr.Textbox(label="Teks Atas", placeholder="TEXT ATAS", lines=2)
                    single_bottom = gr.Textbox(label="Teks Bawah", placeholder="TEXT BAWAH", lines=2)

                    with gr.Row():
                        single_size = gr.Slider(10, 100, value=40, step=2, label="Ukuran Font")
                        single_font = gr.Dropdown(
                            choices=["Impact", "Roboto", "Open Sans", "Lato", "Montserrat", "Poppins", "Arial", "Comic Sans MS"],
                            value="Impact",
                            label="Font"
                        )

                    single_color = gr.ColorPicker(value="#ffffff", label="Warna Font")

                    with gr.Accordion("Position Settings", open=False):
                        single_top_y = gr.Slider(0, 1000, value=50, step=5, label="Posisi Y Atas")
                        single_bottom_y = gr.Slider(0, 1000, value=900, step=5, label="Posisi Y Bawah")

                    single_generate_btn = gr.Button("Generate Meme", variant="primary")

                    with gr.Row():
                        single_filename = gr.Textbox(label="Nama File", value="meme_output", placeholder="nama_file")
                        single_save_btn = gr.Button("Save Meme")

                    single_status = gr.Textbox(label="Status")

                with gr.Column():
                    single_output = gr.Image(label="Preview Meme")

            single_generate_btn.click(
                fn=generate_single_meme,
                inputs=[single_image, single_top, single_bottom, single_size, single_color, single_font, single_top_y, single_bottom_y],
                outputs=single_output
            )

            single_save_btn.click(
                fn=save_single_meme,
                inputs=[single_output, single_filename],
                outputs=single_status
            )

        # TAB 2: BATCH MODE
        with gr.Tab("Batch Mode"):
            gr.Markdown("### Generate multiple memes dengan text yang sama")

            with gr.Row():
                with gr.Column():
                    batch_files = gr.File(
                        label="Upload Multiple Gambar (bisa pilih banyak sekaligus)",
                        file_count="multiple"
                    )

                    batch_top = gr.Textbox(label="Teks Atas", placeholder="TEXT ATAS", lines=2)
                    batch_bottom = gr.Textbox(label="Teks Bawah", placeholder="TEXT BAWAH", lines=2)

                    with gr.Row():
                        batch_size = gr.Slider(10, 100, value=40, step=2, label="Ukuran Font")
                        batch_font = gr.Dropdown(
                            choices=["Impact", "Roboto", "Open Sans", "Lato", "Montserrat", "Poppins", "Arial", "Comic Sans MS"],
                            value="Impact",
                            label="Font"
                        )

                    batch_color = gr.ColorPicker(value="#ffffff", label="Warna Font")

                    with gr.Accordion("Position Settings", open=False):
                        batch_top_y = gr.Slider(0, 1000, value=50, step=5, label="Posisi Y Atas")
                        batch_bottom_y = gr.Slider(0, 1000, value=900, step=5, label="Posisi Y Bawah")

                    batch_generate_btn = gr.Button("Generate All Memes", variant="primary")
                    batch_status = gr.Textbox(label="Status", lines=3)

                with gr.Column():
                    batch_gallery = gr.Gallery(label="Preview Memes", columns=2, height="auto")

            batch_generate_btn.click(
                fn=generate_batch_memes,
                inputs=[batch_files, batch_top, batch_bottom, batch_size, batch_color, batch_font, batch_top_y, batch_bottom_y],
                outputs=[batch_gallery, batch_status]
            )

    gr.Markdown("""
    ## Tips:
    - **Single Mode**: Upload 1 gambar, preview langsung, save manual
    - **Batch Mode**: Upload multiple gambar (Ctrl+Click untuk pilih banyak), text sama semua, auto save ke folder + ZIP
    - Font 'Impact' adalah font klasik untuk meme
    - Gunakan warna putih (#ffffff) untuk keterbacaan terbaik
    - Batch mode akan create folder dengan timestamp dan ZIP file otomatis
    """)

if __name__ == "__main__":
    demo.launch(share=False)
