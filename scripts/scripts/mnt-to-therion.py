import os
import sys


#Export depuis QGIS : Utilisez Raster > Conversion > Traduire (Convertir le format) et choisissez le format AAIGrid (.asc). Assurez-vous que vos pixels sont carrés (dx == dy).
#Poids du fichier : Si votre MNT est très fin (ex. RGE Alti 1m ou LiDAR HD), le fichier .th résultant peut devenir très lourd et ralentir la compilation dans Therion. Il est souvent judicieux de rééchantillonner le raster à 5 m ou 10 m dans QGIS avant l'export si la zone est vaste.
#Orientation : Le script lit et écrit les données du Nord vers le Sud, ce qui correspond à l'ordre natif attendu par l'instruction grid de Therion. Si vous observez une inversion haut/bas dans Loch, vous pouvez ajouter grid-flip vertical juste avant la ligne grid.

def read_asc(asc_path):
    """Lit un fichier MNT ASCII Grid (.asc) et retourne l'en-tête et les données."""
    header = {}
    data_lines = []
    
    with open(asc_path, 'r', encoding='utf-8') as f:
        # Lecture de l'en-tête (les 6 premières lignes typiquement)
        while len(header) < 6:
            line = f.readline()
            if not line:
                break
            parts = line.strip().split()
            if len(parts) == 2:
                key = parts[0].lower()
                val = float(parts[1])
                header[key] = val
            elif len(parts) > 2:
                # Cas où le fichier n'a que 5 lignes d'en-tête (pas de nodata_value)
                data_lines.append(parts)
                break
                
        # Lecture de la matrice d'altitudes
        for line in f:
            stripped = line.strip()
            if stripped:
                data_lines.append(stripped.split())

    return header, data_lines

def generate_mnt_th(asc_path, output_th="mnt.th", cs="EPSG:2154"):
    """
    Génère un fichier .th contenant la grille MNT pour Therion.
    
    Paramètres:
        asc_path  : Chemin vers le fichier .asc (ESRI ASCII Grid)
        output_th : Nom du fichier .th en sortie
        cs        : Système de coordonnées Therion (défaut: EPSG:2154 pour Lambert 93)
    """
    if not os.path.exists(asc_path):
        raise FileNotFoundError(f"Fichier MNT introuvable : {asc_path}")

    header, data_lines = read_asc(asc_path)

    ncols = int(header['ncols'])
    nrows = int(header['nrows'])
    cellsize = header['cellsize']
    nodata = header.get('nodata_value', -9999)

    # Gestion de xllcorner / yllcorner vs xllcenter / yllcenter
    # Therion attend les coordonnées du coin inférieur gauche (xll, yll)
    if 'xllcorner' in header:
        xll = header['xllcorner']
        yll = header['yllcorner']
    elif 'xllcenter' in header:
        xll = header['xllcenter'] - (cellsize / 2.0)
        yll = header['yllcenter'] - (cellsize / 2.0)
    else:
        raise ValueError("En-tête ASCII invalide : xllcorner ou xllcenter manquant.")

    # Vérification de cohérence du nombre de lignes
    if len(data_lines) != nrows:
        print(f"⚠️ Attention : l'en-tête indique {nrows} lignes, mais {len(data_lines)} ont été lues.")

    # Construction du fichier Therion
    with open(output_th, 'w', encoding='utf-8') as f:
        f.write("encoding  utf-8\n\n")
        f.write("surface\n")
        f.write(f"  cs {cs}\n")
        f.write(f"  grid {xll:.2f} {yll:.2f} {cellsize:.2f} {cellsize:.2f} {ncols} {nrows}\n")
        
        # Dans un .asc, la première ligne est le NORD (haut) et la dernière est le SUD (bas).
        # Therion attend également les lignes du NORD au SUD (avec grid-flip none par défaut).
        for row in data_lines:
            formatted_vals = []
            for val in row:
                try:
                    num = float(val)
                    # Therion utilise -9999 (ou la valeur par défaut) pour les trous,
                    # ou 'none' selon les versions; on conserve une valeur propre
                    if num == nodata:
                        formatted_vals.append("0.00") # À adapter si besoin (ou laisser nodata)
                    else:
                        formatted_vals.append(f"{num:.2f}")
                except ValueError:
                    formatted_vals.append(val)
            
            f.write("  " + " ".join(formatted_vals) + "\n")
            
        f.write("endsurface\n")

    print(f"✓ Fichier '{output_th}' généré avec succès !")
    print(f"  Dimensions : {ncols} colonnes x {nrows} lignes")
    print(f"  Résolution : {cellsize} m/pixel")
    print(f"  Origine (Bas-Gauche) : {xll:.2f}, {yll:.2f}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage : python asc_to_therion.py <mon_mnt.asc> [EPSG:2154] [mnt.th]")
        sys.exit(1)

    asc_file = sys.argv[1]
    coord_sys = sys.argv[2] if len(sys.argv) > 2 else "EPSG:2154"
    out_file = sys.argv[3] if len(sys.argv) > 3 else "mnt.th"

    try:
        generate_mnt_th(asc_file, output_th=out_file, cs=coord_sys)
    except Exception as e:
        print(f"Erreur : {e}")