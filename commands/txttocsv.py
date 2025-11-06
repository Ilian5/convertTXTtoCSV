import discord
from discord import app_commands
import asyncio
import csv
import io
import re

# === Colonnes à garder (par nom) ===
COLUMNS_TO_KEEP = ["order-id", "url-label", "sku", "payments-date", "recipient-name", "ship-address-1", "ship-address-2", "ship-address-3", "ship-postal-code", "ship-city", "ship-country", "buyer-phone-number", "quantity-purchased", "product-name"]

async def setup(tree: app_commands.CommandTree, guild: discord.Object):

    @tree.command(
        name="txttocsv",
        description="Convertir un fichier txt en fichier csv (avec ajout des colonnes manquantes)",
        guild=guild
    )
    @app_commands.describe(file="Fichier txt à transformer")
    async def txt_to_csv(interaction: discord.Interaction, file: discord.Attachment):
        if not file.filename.endswith(".txt"):
            await interaction.response.send_message("Merci d'envoyer un fichier .txt uniquement.", ephemeral=True)
            return

        await interaction.response.send_message("Traitement en cours...", ephemeral=True)

        # Lecture du contenu
        content_bytes = await file.read()
        content_str = content_bytes.decode("utf-8")

        # Séparation des lignes
        lines = content_str.strip().splitlines()

        # Détection du séparateur
        if all('\t' in line for line in lines):
            sep = '\t'
        elif all(';' in line for line in lines):
            sep = ';'
        elif all(',' in line for line in lines):
            sep = ','
        else:
            sep = r"\s+"  # espaces multiples

        # Lecture de la première ligne (en-têtes)
        header_line = lines[0].strip()
        if sep == r"\s+":
            headers = re.split(sep, header_line)
        else:
            headers = header_line.split(sep)

        # Création d’un dictionnaire : nom -> index
        header_map = {h: i for i, h in enumerate(headers)}

        # Liste pour stocker les lignes filtrées
        data_rows = []

        # Parcours de toutes les lignes du fichier
        for line in lines[1:]:
            if sep == r"\s+":
                row = re.split(sep, line.strip())
            else:
                row = line.strip().split(sep)

            new_row = []
            for col in COLUMNS_TO_KEEP:
                if col in header_map and header_map[col] < len(row):
                    value = row[header_map[col]].strip()

                    # Cas particulier : numéro de téléphone
                    if col == "buyer-phone-number":
                        value = re.sub(r"[^0-9+]", "", value)  # nettoie le numéro
                        if value.startswith("+33"):
                            pass
                        elif value.startswith("0"):
                            value = "+33" + value[1:]
                        elif not value.startswith("+"):
                            value = "+33" + value
                    if col == "order-id":
                        value = f"https://sellercentral.amazon.fr/orders-v3/order/{value}/confirm-shipment"

                    new_row.append(value)
                else:
                    new_row.append("")  # colonne absente → vide

            data_rows.append(new_row)

        # === Tri par colonne "sku" (si elle existe) ===
        if "payments-date" in COLUMNS_TO_KEEP:
            sku_index = COLUMNS_TO_KEEP.index("payments-date")
            data_rows.sort(key=lambda x: x[sku_index] if sku_index < len(x) else "")

        # === Création du CSV final ===
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(COLUMNS_TO_KEEP)
        writer.writerows(data_rows)

        # Envoi du fichier CSV
        output.seek(0)
        csv_bytes = io.BytesIO(output.getvalue().encode("utf-8"))
        csv_filename = file.filename.replace(".txt", "_formatted.csv")

        await interaction.followup.send(
            content="Conversion terminée ✅ (colonnes manquantes ajoutées avec valeurs vides)",
            file=discord.File(csv_bytes, filename=csv_filename),
            ephemeral=True
        )