# Projeto: Automação de Testes - Demoblaze (Avaliação A3)
# CT-05: Exclusão de Produto do Carrinho

import time
from datetime import datetime
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

SITE = "https://www.demoblaze.com/"
PASTA_EVIDENCIAS = Path(__file__).resolve().parents[1] / "Evidencias"


def mostrar_etapa(mensagem):
    print(f"\n[CT-05] {mensagem}", flush=True)
    time.sleep(1.5)


def criar_estrutura_evidencias(nome_produto):
    """Cria a subpasta estruturada com data/hora e o README.txt exigido pela A3."""
    data_hora = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    # Higieniza o nome do produto para evitar espaços ou caracteres especiais no caminho da pasta
    nome_limpo = (
        nome_produto.replace(" ", "_")
        .replace("ç", "c")
        .replace("ã", "a")
        .title()
    )

    # Cria o caminho: Evidencias/CT-05/Excluir_Samsung_Galaxy_S6_Data_Hora
    caminho_pasta = PASTA_EVIDENCIAS / "CT-05" / f"Excluir_{nome_limpo}_{data_hora}"
    caminho_pasta.mkdir(parents=True, exist_ok=True)

    caminho_readme = caminho_pasta / "README.txt"
    with open(caminho_readme, "w", encoding="utf-8") as f:
        f.write("Detalhes da Execucao - CT-05 (Exclusao de Produto do Carrinho)\n")
        f.write(f"Produto Testado: {nome_produto}\n")
        f.write(f"Data e Hora: {data_hora}\n")
        f.write("Status Inicial: Em execucao...\n")

    return caminho_pasta, caminho_readme


def atualizar_readme_sucesso(caminho_readme, total_antes, total_depois):
    """Atualiza o README.txt confirmando a remoção do item e a atualização do total."""
    total_final_formatado = f"${total_depois}" if total_depois else "$0 (carrinho vazio)"
    with open(caminho_readme, "a", encoding="utf-8") as f:
        f.write("Resultado Final: SUCESSO. Produto removido e tabela do carrinho limpa.\n")
        f.write(f"Total Antes da Exclusao: ${total_antes}\n")
        f.write(f"Total Apos a Exclusao: {total_final_formatado}\n")


def test_ct05_excluir_item_do_carrinho(nome_produto="Samsung galaxy s6"):
    """
    Adiciona um produto ao carrinho no Demoblaze, acessa o menu 'Cart',
    clica em 'Delete' na linha do produto e valida se a tabela foi limpa
    e o valor total atualizado.
    """
    pasta_teste, caminho_readme = criar_estrutura_evidencias(nome_produto)

    opcoes = webdriver.ChromeOptions()
    opcoes.add_argument("--window-size=1366,1000")
    navegador = webdriver.Chrome(options=opcoes)

    try:
        # 1. Acessa a página inicial e aguarda a vitrine carregar
        navegador.get(SITE)
        WebDriverWait(navegador, 20).until(
            EC.visibility_of_element_located((By.ID, "tbodyid"))
        )
        mostrar_etapa("Página inicial do Demoblaze carregada.")

        # Print 1: Página inicial
        navegador.save_screenshot(str(pasta_teste / "1_pagina_inicial.png"))

        # 2. Localiza e abre o produto escolhido
        link_produto = WebDriverWait(navegador, 15).until(
            EC.element_to_be_clickable(
                (By.XPATH, f"//div[@id='tbodyid']//a[contains(normalize-space(.), '{nome_produto}')]")
            )
        )
        mostrar_etapa(f"Abrindo produto '{nome_produto}' para adicionar ao carrinho...")
        link_produto.click()

        # 3. Adiciona o produto ao carrinho e aceita o alerta
        WebDriverWait(navegador, 15).until(EC.url_contains("prod.html"))
        botao_adicionar = WebDriverWait(navegador, 15).until(
            EC.element_to_be_clickable(
                (By.XPATH, "//a[contains(normalize-space(.), 'Add to cart')]")
            )
        )
        botao_adicionar.click()

        alerta = WebDriverWait(navegador, 15).until(EC.alert_is_present())
        mostrar_etapa(f"Produto adicionado (alerta: '{alerta.text}'). Acessando o carrinho...")
        alerta.accept()

        # 4. Acessa o menu 'Cart' e aguarda o item e o valor total aparecerem
        menu_carrinho = WebDriverWait(navegador, 15).until(
            EC.element_to_be_clickable((By.ID, "cartur"))
        )
        menu_carrinho.click()

        WebDriverWait(navegador, 15).until(EC.url_contains("cart.html"))
        linha_item = WebDriverWait(navegador, 15).until(
            EC.visibility_of_element_located(
                (By.XPATH, f"//tbody[@id='tbodyid']/tr[td[contains(normalize-space(.), '{nome_produto}')]]")
            )
        )
        WebDriverWait(navegador, 15).until(
            lambda d: d.find_element(By.ID, "totalp").text.strip() != ""
        )
        total_antes = navegador.find_element(By.ID, "totalp").text.strip()
        mostrar_etapa(f"Item confirmado no carrinho. Total atual: ${total_antes}")

        # Print 2: Carrinho com o item presente antes de clicar em Delete
        time.sleep(1)
        navegador.save_screenshot(str(pasta_teste / "2_carrinho_antes_exclusao.png"))

        # 5. Localiza e clica no botão 'Delete' na linha do produto
        botao_delete = linha_item.find_element(
            By.XPATH, ".//a[contains(normalize-space(.), 'Delete')]"
        )
        mostrar_etapa("Clicando em 'Delete' para remover o produto do carrinho...")
        botao_delete.click()

        # 6. Aguarda a linha antiga ser removida do DOM (o Demoblaze recarrega a tabela após o Delete)
        WebDriverWait(navegador, 15).until(EC.staleness_of(linha_item))
        WebDriverWait(navegador, 15).until(
            EC.presence_of_element_located((By.ID, "tbodyid"))
        )
        time.sleep(2)  # Garante que a requisição de atualização do carrinho finalizou

        # 7. Valida se a tabela está vazia e se o total foi zerado/limpo
        linhas_restantes = navegador.find_elements(By.XPATH, "//tbody[@id='tbodyid']/tr")
        total_depois = navegador.find_element(By.ID, "totalp").text.strip()

        assert len(linhas_restantes) == 0, (
            f"O carrinho deveria estar vazio, mas ainda possui {len(linhas_restantes)} item(ns)."
        )
        assert total_depois == "", (
            f"O total deveria ter sido limpo após a exclusão, mas exibiu: '{total_depois}'"
        )

        mostrar_etapa("Produto removido com sucesso! Tabela limpa e total atualizado.")

        # Print 3: Carrinho vazio após a exclusão
        navegador.save_screenshot(str(pasta_teste / "3_carrinho_apos_exclusao.png"))

        atualizar_readme_sucesso(caminho_readme, total_antes, total_depois)
        print(f"\n[SUCESSO] Evidências e README salvos na pasta:\n{pasta_teste}")

    finally:
        print("\nFechando o navegador em 2 segundos...", flush=True)
        time.sleep(2)
        navegador.quit()


if __name__ == "__main__":
    # Permite testar este arquivo individualmente se desejar
    test_ct05_excluir_item_do_carrinho("Samsung galaxy s6")