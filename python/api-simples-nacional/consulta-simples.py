from pathlib import Path
import subprocess
import pyautogui as auto
import pyperclip
import time
import quopri
import os
import json
import sys
from bs4 import BeautifulSoup

auto.PAUSE = 0.5
auto.FAILSAFE = False
auto.useImageNotFoundException(False)

BASE_DIR = Path(__file__).resolve().parent
SIMPLES_URL = "https://www8.receita.fazenda.gov.br/simplesnacional/aplicacoes.aspx\\?id=21"
BROWSER_WINDOW_X = 0
BROWSER_WINDOW_Y = 0
BROWSER_WINDOW_HEIGHT = 800
BROWSER_WINDOW_WIDTH = 850
BROWSER_WINDOW_COORDS_TUPLE = (BROWSER_WINDOW_X, BROWSER_WINDOW_Y, BROWSER_WINDOW_WIDTH, BROWSER_WINDOW_HEIGHT)
outputPath = None
openedSubprocess = None
id = None

def wait(seconds: int):
    time.sleep(seconds)

def openBrowserOnURL(SIMPLES_URL):
    global openedSubprocess

    args = [
        "msedge.exe",
        f"--user-data-dir={BASE_DIR}/browser_tmp" ,
        "--no-first-run",
        "--disable-background-networking",
        "--no-default-browser-check",
        "--disable-session-crashed-bubble",
        f"--window-size={BROWSER_WINDOW_HEIGHT},{BROWSER_WINDOW_WIDTH}",
        f"--window-position={BROWSER_WINDOW_X},{BROWSER_WINDOW_Y}",
        SIMPLES_URL
    ]

    openedSubprocess = subprocess.Popen(args)
    time.sleep(10)

def typeId(id: str):
    coords = waitForElement(f'{BASE_DIR}/images/caixa_cnpj.PNG', BROWSER_WINDOW_COORDS_TUPLE)
        
    clickToElement(coords)
    pyperclip.copy(id)
    auto.hotkey("ctrl", "v")

def clickToElement(coords: tuple):
    auto.click(auto.center(coords))

def saveAsMHTML(outputFilename):
    auto.hotkey("ctrl", "s")

    waitForElement(f'{BASE_DIR}/images/botao_salvar.PNG', BROWSER_WINDOW_COORDS_TUPLE)
    
    pyperclip.copy(outputFilename.replace("/", "\\"))
    auto.hotkey("ctrl", "v")
    auto.hotkey("tab")
    auto.hotkey("down")
    auto.hotkey("down")
    auto.hotkey("down")
    auto.hotkey("up")
    auto.press("enter")
    auto.hotkey("alt", "l")

def closeBrowser():
    if(openedSubprocess):
        openedSubprocess.kill()

def getHTMLData(outputFilename):
    with open(outputFilename, "r", encoding="utf-8") as file:
        decoded = quopri.decodestring(file.read()).decode("utf-8", errors="ignore")
        soup = BeautifulSoup(decoded, "html.parser")

        return soup.find_all("h3")
    
def generateReport(outputFilename):
    selectedFields = [
        "Situação Atual",
        "Eventos Futuros (Simples Nacional)"
    ]
    
    reportObject = {
        "failure": False,
        "optanteSimplesNacional": None,
        "optanteSIMEI": None,
        "desenquadramentoFuturo": None
    }

    htmlData = getHTMLData(outputFilename)

    for element in htmlData:
        header = element.get_text()

        if(header in selectedFields):
            formatObject(header, element, reportObject)

    if any(key is None for key in reportObject.values()):
        reportObject["failure"] = True

    print(json.dumps(reportObject), flush=True)
      
def formatObject(header, element, reportObject):
    text = element.parent.find_next_sibling().get_text()

    if(header == "Situação Atual"):
        reportObject["optanteSimplesNacional"] = "Situação no Simples Nacional: Optante" in text
        reportObject["optanteSIMEI"] = "Situação no SIMEI: Enquadrado no SIMEI" in text

    elif(header == "Eventos Futuros (Simples Nacional)"):
        if("Não Existem" in text):
            reportObject["desenquadramentoFuturo"] = False
            return
        
        reportObject["desenquadramentoFuturo"] = "Exclusão" in text

def cleanTempFiles():
    for file in os.listdir(outputPath):
        if(file.lower().endswith(".mhtml")):
            filename = f'{outputPath}/{file}'

            try:
                os.remove(filename)

            except (FileNotFoundError, PermissionError):
                pass

def waitForElement(elementImagePath: str, coords: tuple = None):
    if(not elementImagePath):
        raise Exception("Caminho da imagem não encontrado.")
    
    BROWSER_URL_OFFSET_SIZE = 200
    TIMEOUT = 20
    init = time.time()
    fullscan = coords == None
    
    while time.time() - init < TIMEOUT:
        location = None

        if fullscan:
            location = auto.locateOnScreen(elementImagePath)

        else:
            location = auto.locateOnScreen(
            image=elementImagePath,
            region=(coords[0], coords[1] + BROWSER_URL_OFFSET_SIZE, coords[2], coords[3]))

        if location is not None:
            # print(location, flush=True)
            return location

        time.sleep(0.1)

    raise LookupError(elementImagePath.replace("\\", "/"))

def takeScreenShot(name):
    screenshot = auto.screenshot()
    screenshot.save(f'{BASE_DIR}/screenshots/{name}.png')

def clickToSearch():
    auto.hotkey("tab")
    auto.hotkey("enter")

def clickMoreInfo():
    coords = waitForElement(f'{BASE_DIR}/images/botao_mais_informações.PNG', BROWSER_WINDOW_COORDS_TUPLE)
        
    clickToElement(coords)

def waitForPageDetails():
    waitForElement(f'{BASE_DIR}/images/img_periodos_anteriores.PNG', BROWSER_WINDOW_COORDS_TUPLE)

def run():
    global outputPath
    global id

    try:
        if(len(sys.argv) < 3):
            raise SyntaxError
        
        outputPath = os.getcwd() if sys.argv[1] == "." else sys.argv[1]
        
        if(not os.path.isdir(outputPath)):
            raise NotADirectoryError
        
        id = sys.argv[2]
        outputFilename = f'{outputPath}/{id}-{int(time.time())}.mhtml'

        openBrowserOnURL(SIMPLES_URL)
        typeId(id)
        clickToSearch()
        clickMoreInfo()
        waitForPageDetails()
        saveAsMHTML(outputFilename)
        generateReport(outputFilename)

    except SyntaxError:
        print(
            '{"failure": true,' \
            '"message": "Informe os parâmetros conforme o exemplo: python.exe [arquivo.py] [pasta de saída] [cnpj]"}',
            flush=True)

    except NotADirectoryError:
        print(
            '{"failure": true, "message": "O caminho do diretório não é válido"}',
            flush=True)
        
    except LookupError as e:
        takeScreenShot(id)
        print(
            f'{{"failure": true, "message": "Falha ao encontrar imagem [{e}]"}}',
            flush=True)

    except Exception as e:
        # print('{"failure": true, "message": "unknown error"}', flush=True)
        print(f'{{"failure": true, "message": "{e}"}}', flush=True)

    finally:
        cleanTempFiles()
        closeBrowser()

run()