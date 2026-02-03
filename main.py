import os
from time import sleep

import requests
from bs4 import BeautifulSoup
from weasyprint import CSS, HTML

URL = "https://tsundoku.com.br/manga/liberte-aquela-bruxa/"


def main():
    try:
        home = requests.get(URL, timeout=10)
        home.raise_for_status()
    except requests.RequestException as e:
        print(f"Erro ao acessar URL: {e}")
        return

    soup = BeautifulSoup(home.text, "html.parser")

    # Find last chapter
    last_chapter = soup.find("span", class_="epcur epcurlast")
    if not last_chapter:
        print("Não foi possível encontrar o último capítulo")
        return

    last_chapter_text_formatted = last_chapter.text.strip().split(" ")[-1]
    total_chapter = int(last_chapter_text_formatted)

    chapter_list = soup.find("div", class_="eplister", id="chapterlist")
    ul = chapter_list.find("ul")
    li = ul.find_all("li")

    # Criar diretório
    os.makedirs("chapters/pdf", exist_ok=True)

    # Lista para armazenar todo o conteúdo HTML
    all_chapters_html = []
    chapters_processed = 0

    # Inverter a lista para processar do primeiro ao último capítulo
    li_reversed = list(reversed(li))

    for chapter in li_reversed:
        try:
            element_a = chapter.find("a")
            chapter_title = element_a.find(
                "span", class_="chapternum"
            ).text.strip()
            chapter_url = element_a["href"]

            print(f"Processando: {chapter_title}")

            chapter_request = requests.get(chapter_url, timeout=10)
            chapter_request.raise_for_status()
            chapter_soup = BeautifulSoup(chapter_request.text, "html.parser")

            # Pegar o título verdadeiro do capítulo
            title_element = chapter_soup.find("h1", class_="entry-title")
            real_title = (
                title_element.text.strip() if title_element else chapter_title
            )
            real_title = f"{real_title.split('–')[2]} – {real_title.split('–')[3]}"

            # Pegar o conteúdo principal
            div_principal = chapter_soup.find("div", class_="div_principal")

            if not div_principal:
                print(f"Conteúdo não encontrado para {chapter_title}")
                continue

            # Criar HTML do capítulo com título
            chapter_html = f"""
            <div class="chapter">
                <h1 class="chapter-title">{real_title}</h1>
                <div class="chapter-content">
                    {div_principal.decode_contents()}
                </div>
            </div>
            """

            all_chapters_html.append(chapter_html)
            chapters_processed += 1
            print(f"✓ Capítulo {chapters_processed} adicionado: {real_title}")

            # Pequeno delay para não sobrecarregar o servidor
            sleep(0.5)

        except Exception as e:
            print(f"✗ Erro ao processar {chapter_title}: {e}")
            continue

    if not all_chapters_html:
        print("Nenhum capítulo foi processado com sucesso.")
        return

    print(f"\nGerando PDF único com {chapters_processed} capítulos...")

    # Criar HTML completo com todos os capítulos
    full_html = f"""
    <!DOCTYPE html>
    <html lang="pt-BR">
    <head>
        <meta charset="UTF-8">
        <title>Liberte Aquela Bruxa</title>
    </head>
    <body>
        {"".join(all_chapters_html)}
    </body>
    </html>
    """

    # CSS para estilização
    css = CSS(
        string="""
        @page {
            size: A4;
            margin: 2cm;
        }

        body {
            font-family: Georgia, serif;
            font-size: 12pt;
            line-height: 1.6;
            color: #333;
        }

        .chapter {
            page-break-before: always;
        }

        .chapter:first-child {
            page-break-before: avoid;
        }

        .chapter-title {
            font-size: 18pt;
            font-weight: bold;
            text-align: center;
            margin-bottom: 2em;
            padding-bottom: 1em;
            border-bottom: 2px solid #333;
            color: #000;
        }

        .chapter-content {
            text-align: justify;
        }

        .chapter-content p {
            margin-bottom: 1em;
            text-indent: 1.5em;
        }

        .chapter-content p:first-child {
            text-indent: 0;
        }
    """
    )

    # Gerar PDF único
    pdf_path = "chapters/pdf/Liberte_Aquela_Bruxa_Completo.pdf"
    HTML(string=full_html).write_pdf(pdf_path, stylesheets=[css])

    print(f"\n{'=' * 50}")
    print(f"PDF gerado com sucesso: {pdf_path}")
    print(f"Total de capítulos: {chapters_processed}/{total_chapter}")
    print(f"{'=' * 50}")


if __name__ == "__main__":
    main()
