import os
import sys
from PIL import Image

def read_pgw(pgw_path):
    """Lit un fichier world file (.pgw) et retourne les 6 paramètres affines."""
    with open(pgw_path, 'r', encoding='utf-8') as f:
        lines = [float(line.strip()) for line in f.readlines() if line.strip()]
    
    if len(lines) != 6:
        raise ValueError(f"Le fichier {pgw_path} ne contient pas exactement 6 lignes.")
    
    return lines # [A, D, B, E, C, F]

def generate_surface_th(png_path, pgw_path=None, output_th=None, cs="UTM32"):
    """
    Génère un fichier surface.th à partir d'un PNG et de son PGW.
    
    Paramètres:
        png_path  : Chemin vers l'image PNG
        pgw_path  : Chemin vers le fichier PGW (déduit du PNG si None)
        output_th : Chemin du fichier .th en sortie (défaut: surface.th dans le dossier du PNG)
        cs        : Système de coordonnées Therion (défaut: UTM32)
    """
    if not os.path.exists(png_path):
        raise FileNotFoundError(f"Image introuvable : {png_path}")
        
    if pgw_path is None:
        base, _ = os.path.splitext(png_path)
        pgw_path = base + ".pgw"
        
    if not os.path.exists(pgw_path):
        raise FileNotFoundError(f"Fichier world file introuvable : {pgw_path}")

    if output_th is None:
        output_th = os.path.join(os.path.dirname(png_path), "surface.th")

    # 1. Lecture des dimensions de l'image
    with Image.open(png_path) as img:
        width, height = img.size

    # 2. Lecture du PGW
    # A: résolution X (largeur pixel)
    # D: rotation ligne
    # B: rotation colonne
    # E: résolution Y (négative)
    # C: coordonnée X du centre du pixel supérieur gauche
    # F: coordonnée Y du centre du pixel supérieur gauche
    A, D, B, E, C, F = read_pgw(pgw_path)

    if D != 0 or B != 0:
        print("⚠️ Attention : ce PGW contient une rotation (D ou B != 0).")
        print("Therion ne gère pas directement les bitmaps inclinés. Pensez à redresser l'image dans QGIS.")

    # 3. Calcul des coordonnées réelles des bords (et non des centres de pixels)
    # Bord haut-gauche (pixel 0, 0)
    x_ul = C - (A / 2.0)
    y_ul = F - (E / 2.0)

    # Bord bas-droit (pixel width, height)
    x_lr = x_ul + (width * A)
    y_lr = y_ul + (height * E)

    # Pour Therion, on utilise traditionnellement les coins Bas-Gauche (SW) et Haut-Droit (NE)
    x_sw = min(x_ul, x_lr)
    y_sw = min(y_ul, y_lr)
    
    x_ne = max(x_ul, x_lr)
    y_ne = max(y_ul, y_lr)

    # Nom relatif du fichier image à écrire dans le .th
    img_filename = os.path.basename(png_path)

    # 4. Écriture du fichier surface.th
    th_content = f"""encoding  utf-8

surface
  cs {cs}
  bitmap "{img_filename}" [0 0 {x_sw:.2f} {y_sw:.2f} {width} {height} {x_ne:.2f} {y_ne:.2f}]
endsurface
"""
    with open(output_th, 'w', encoding='utf-8') as f:
        f.write(th_content)

    print(f"✓ Fichier '{output_th}' généré avec succès !")
    print(f"  Image : {img_filename} ({width} x {height} px)")
    print(f"  Coin Bas-Gauche (0, 0)         : {x_sw:.2f}, {y_sw:.2f}")
    print(f"  Coin Haut-Droit ({width}, {height}) : {x_ne:.2f}, {y_ne:.2f}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage : python png-to-therion.py <mon_image.png> [UTM32] [surface.th]")
        sys.exit(1)

    png_file = sys.argv[1]
    coord_sys = sys.argv[2] if len(sys.argv) > 2 else "UTM32"
    out_file = sys.argv[3] if len(sys.argv) > 3 else None

    try:
        generate_surface_th(png_file, output_th=out_file, cs=coord_sys)
    except Exception as e:
        print(f"Erreur : {e}")