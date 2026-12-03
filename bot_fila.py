import os
import re
import time
import tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

URL_EVENTO = "https://www.ticketmaster.com.br/event/vg-sandy-junior"
TOTAL_NAVEGADORES = 10

BASE_DIR = Path(__file__).resolve().parent
CHROME_PORTATIL = BASE_DIR / "chrome-win64" / "chrome.exe"
CHROMEDRIVER_LOCAL = BASE_DIR / "chromedriver-win64" / "chromedriver.exe"


def configurar_driver(instancia_id: int) -> webdriver.Chrome:
    if not CHROME_PORTATIL.exists():
        raise FileNotFoundError(f"Executável do Chrome não encontrado em: {CHROME_PORTATIL}")

    options = Options()
    options.binary_location = str(CHROME_PORTATIL)


    perfil_temp = os.path.join(tempfile.gettempdir(), f"selenium_tm_perfil_{instancia_id}")
    options.add_argument(f"--user-data-dir={perfil_temp}")


    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--start-maximized")
    options.add_argument("--lang=pt-BR")
    options.add_experimental_option("detach", True)


    if CHROMEDRIVER_LOCAL.exists():
        service = Service(executable_path=str(CHROMEDRIVER_LOCAL))
        driver = webdriver.Chrome(service=service, options=options)
    else:
        driver = webdriver.Chrome(options=options)


    ua_nativo = driver.execute_script("return navigator.userAgent;")
    ua_limpo = ua_nativo.replace("HeadlessChrome", "Chrome")

    match_versao = re.search(r"Chrome/(\d+)", ua_limpo)
    versao_major = match_versao.group(1) if match_versao else "158"


    driver.execute_cdp_cmd(
        "Network.setUserAgentOverride",
        {
            "userAgent": ua_limpo,
            "acceptLanguage": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
            "platform": "Windows",
            "userAgentMetadata": {
                "brands": [
                    {"brand": "Google Chrome", "version": versao_major},
                    {"brand": "Chromium", "version": versao_major},
                    {"brand": "Not_A Brand", "version": "24"},
                ],
                "fullVersionList": [
                    {"brand": "Google Chrome", "version": f"{versao_major}.0.0.0"},
                    {"brand": "Chromium", "version": f"{versao_major}.0.0.0"},
                    {"brand": "Not_A Brand", "version": "24.0.0.0"},
                ],
                "platform": "Windows",
                "platformVersion": "15.0.0",
                "architecture": "x86",
                "model": "",
                "mobile": False,
                "bitness": "64",
                "wow64": False,
            },
        },
    )

 
    driver.execute_cdp_cmd(
        "Page.addScriptToEvaluateOnNewDocument",
        {
            "source": """
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
            """
        },
    )

    print(f"[Navegador {instancia_id:02d}] Pronto | UA: {ua_limpo}")
    return driver


def entrar_na_fila(instancia_id: int):
    try:
        print(f"[Navegador {instancia_id:02d}] Abrindo Chrome portátil...")
        driver = configurar_driver(instancia_id)
        driver.get(URL_EVENTO)

        wait = WebDriverWait(driver, 40)

        xpath_botao = (
            "//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZÁÉÍÓÚÂÊÔÃÕÇ', "
            "'abcdefghijklmnopqrstuvwxyzáéíóúâêôãõç'), 'esperar na fila')] | "
            "//a[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZÁÉÍÓÚÂÊÔÃÕÇ', "
            "'abcdefghijklmnopqrstuvwxyzáéíóúâêôãõç'), 'esperar na fila')]"
        )

        print(f"[Navegador {instancia_id:02d}] Aguardando botão 'Esperar na fila'...")
        botao_fila = wait.until(EC.element_to_be_clickable((By.XPATH, xpath_botao)))

        time.sleep(1.2)
        botao_fila.click()
        print(f"[Navegador {instancia_id:02d}] Clique realizado! Aguardando na fila...")

        # Mantém a thread ativa monitorando a janela enquanto estiver aberta
        while True:
            time.sleep(15)
            if not driver.window_handles:
                print(f"[Navegador {instancia_id:02d}] Janela fechada pelo usuário.")
                break

    except Exception as e:
        print(f"[Navegador {instancia_id:02d}] Aviso/Encerrado: {type(e).__name__} - {e}")


def main():
    print(f"Usando binário: {CHROME_PORTATIL}")
    print(f"Iniciando {TOTAL_NAVEGADORES} instâncias para: {URL_EVENTO}\n")

    with ThreadPoolExecutor(max_workers=TOTAL_NAVEGADORES) as executor:
        for i in range(1, TOTAL_NAVEGADORES + 1):
            executor.submit(entrar_na_fila, i)
            # Intervalo de 2 segundos entre cada janela para evitar pico de CPU/RAM e bloqueio de IP
            time.sleep(2)


if __name__ == "__main__":
    main()