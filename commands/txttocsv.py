import discord
from discord import app_commands
import csv
import io
import re

# === Colonnes à garder ===
COLUMNS_TO_KEEP = [
    "order-id",
    "url-label",
    "sku",
    "recipient-name",
    "ship-address-1",
    "ship-address-2",
    "ship-postal-code",
    "ship-city",
    "ship-country",
    "buyer-phone-number",
    "quantity-purchased",
    "product-name"
]

async def setup(tree: app_commands.CommandTree, guild: discord.Object):

    @tree.command(
        name="txttocsv",
        description="Convertir un fichier txt en fichier csv et trier par produit le plus vendu",
        guild=guild
    )
    @app_commands.describe(file="Fichier txt à transformer")
    async def txt_to_csv(interaction: discord.Interaction, file: discord.Attachment):

        if not file.filename.endswith(".txt"):
            await interaction.response.send_message(
                "Merci d'envoyer un fichier .txt uniquement.",
                ephemeral=True
            )
            return

        await interaction.response.send_message("Traitement en cours...", ephemeral=True)

        # === Lecture du fichier ===
        content_bytes = await file.read()
        content_str = content_bytes.decode("utf-8")

        lines = content_str.strip().splitlines()

        # === Détection du séparateur ===
        if all('\t' in line for line in lines):
            sep = '\t'
        elif all(';' in line for line in lines):
            sep = ';'
        elif all(',' in line for line in lines):
            sep = ','
        else:
            sep = r"\s+"

        # === En-têtes ===
        header_line = lines[0].strip()
        if sep == r"\s+":
            headers = re.split(sep, header_line)
        else:
            headers = header_line.split(sep)

        header_map = {h: i for i, h in enumerate(headers)}

        data_rows = []

        # === Lecture des lignes ===
        for line in lines[1:]:
            if sep == r"\s+":
                row = re.split(sep, line.strip())
            else:
                row = line.strip().split(sep)

            new_row = []

            for col in COLUMNS_TO_KEEP:
                if col in header_map and header_map[col] < len(row):
                    value = row[header_map[col]].strip()

                    # Téléphone
                    if col == "buyer-phone-number":
                        value = re.sub(r"[^0-9+]", "", value)
                        if value.startswith("+33"):
                            pass
                        elif value.startswith("0"):
                            value = "+33" + value[1:]
                        elif value and not value.startswith("+"):
                            value = "+33" + value

                    # Order ID -> URL
                    if col == "order-id":
                        value = f"https://sellercentral.amazon.fr/orders-v3/order/{value}/confirm-shipment"

                    new_row.append(value)
                else:
                    new_row.append("")

            data_rows.append(new_row)

        # === Index utiles ===
        sku_index = COLUMNS_TO_KEEP.index("sku")
        qty_index = COLUMNS_TO_KEEP.index("quantity-purchased")

        # === Quantité totale par produit ===
        sku_totals = {}

        for row in data_rows:
            sku = row[sku_index]
            try:
                qty = int(row[qty_index])
            except ValueError:
                qty = 0

            sku_totals[sku] = sku_totals.get(sku, 0) + qty

        # === TRI FINAL ===
        # 1) produit le plus vendu
        # 2) regroupement de toutes ses lignes
        data_rows.sort(
            key=lambda row: (
                -sku_totals.get(row[sku_index], 0),
                row[sku_index]
            )
        )

        # === Création du CSV ===
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(COLUMNS_TO_KEEP)
        writer.writerows(data_rows)

        output.seek(0)
        csv_bytes = io.BytesIO(output.getvalue().encode("utf-8"))
        csv_filename = file.filename.replace(".txt", "_formatted.csv")

        # === Envoi ===
        await interaction.followup.send(
            content="Conversion terminée ✅ Produits regroupés et triés par quantité totale",
            file=discord.File(csv_bytes, filename=csv_filename),
            ephemeral=True
        )