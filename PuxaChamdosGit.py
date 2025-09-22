import time
from selenium import webdriver
from selenium.webdriver.edge.service import Service
from selenium.webdriver.edge.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import os
import sys
import configparser

def mostrar_instrucoes():
    print("""
========================================
        AUTOMAÇÃO DE CHAMADOS - INSTRUÇÕES DE USO
========================================
1. Configure o arquivo config.ini com as informações do seu sistema.
2. Certifique-se de que o EdgeDriver está na mesma pasta do programa.
3. Execute este programa e aguarde a abertura do navegador.
4. Faça login manualmente no sistema quando solicitado.
5. NÃO feche o terminal enquanto o programa estiver rodando.
6. Todas as mensagens, erros e logs aparecerão aqui.
7. Para interromper, pressione Ctrl+C ou feche o terminal.
========================================
""")

def carregar_configuracao():
    """Carrega configurações do arquivo config.ini"""
    config = configparser.ConfigParser()
    
    if not os.path.exists('config.ini'):
        criar_config_exemplo()
        print("Arquivo config.ini criado. Configure-o antes de executar o programa.")
        return None
    
    config.read('config.ini')
    return config

def criar_config_exemplo():
    """Cria um arquivo de configuração de exemplo"""
    config = configparser.ConfigParser()
    
    config['SISTEMA'] = {
        'url_inicial': 'https://seu-sistema.exemplo.com/path',
        'titulo_bloco_atividades': 'Atividades para Atendimento',
        'timeout_padrao': '10'
    }
    
    config['SELETORES'] = {
        'botao_acao': 'button_id_ou_xpath',
        'botao_home': 'home_button_id',
        'opcao_tomar_posse': 'texto_da_opcao'
    }
    
    config['CONFIGURACOES'] = {
        'intervalo_verificacao': '15',
        'intervalo_sem_chamados': '60'
    }
    
    with open('config.ini', 'w') as configfile:
        config.write(configfile)

def encontrar_edge_driver():
    """Encontra o EdgeDriver em locais comuns"""
    caminhos_comuns = [
        "msedgedriver.exe",
        "drivers/msedgedriver.exe",
        os.path.expanduser("~/Documents/msedgedriver.exe"),
        os.path.expanduser("~/Desktop/msedgedriver.exe")
    ]
    for caminho in caminhos_comuns:
        if os.path.exists(caminho):
            return caminho
    return None

def fechar_mensagem_ok(driver):
    """Clica no botão OK ou Fechar de mensagem de exceção, se estiver visível."""
    try:
        seletores = [
            "//button[contains(text(), 'OK') or contains(text(), 'Fechar')]",
            "//input[@type='button' and (contains(@value, 'OK') or contains(@value, 'Fechar'))]",
            "//*[@role='button' and (contains(text(), 'OK') or contains(text(), 'Fechar'))]",
            "//button[contains(@class, 'ok-btn') or contains(@class, 'close-btn')]"
        ]
        
        for seletor in seletores:
            try:
                btn = WebDriverWait(driver, 2).until(
                    EC.element_to_be_clickable((By.XPATH, seletor))
                )
                btn.click()
                print("Mensagem de exceção detectada e fechada.")
                time.sleep(1)
                return True
            except:
                continue
                
    except Exception:
        pass
    return False

def encontrar_bloco_atividades(driver, titulo_bloco):
    """Encontra o bloco de atividades usando múltiplas estratégias"""
    print(f"Procurando bloco '{titulo_bloco}'...")
    
    estrategias = [
        f"//*[contains(text(), '{titulo_bloco}')]",
        f"//div[contains(@class, 'portlet') and .//*[contains(text(), '{titulo_bloco.split()[0]}')]]",
        f"//h2[contains(text(), '{titulo_bloco.split()[0]}')]/ancestor::div[contains(@class, 'portlet')]",
        f"//h3[contains(text(), '{titulo_bloco.split()[0]}')]/ancestor::div[contains(@class, 'portlet')]"
    ]
    
    for estrategia in estrategias:
        try:
            elementos = driver.find_elements(By.XPATH, estrategia)
            for elemento in elementos:
                portlet = elemento
                for _ in range(8):
                    classes = portlet.get_attribute('class') or ''
                    if any(cls in classes.lower() for cls in ['portlet', 'widget', 'panel', 'block']):
                        print(f"Bloco encontrado.")
                        return portlet
                    try:
                        portlet = portlet.find_element(By.XPATH, "..")
                    except:
                        break
        except Exception:
            continue
    
    print(f"Bloco '{titulo_bloco}' não encontrado.")
    return None

def encontrar_tabela_chamados(portlet):
    """Encontra a tabela de chamados usando múltiplas estratégias"""
    print("Procurando tabela de chamados...")
    
    estrategias_tabela = [
        ".//table[contains(@class, 'plinner')]",
        ".//table",
        ".//div[contains(@class, 'grid') or contains(@class, 'list')]"
    ]
    
    for estrategia in estrategias_tabela:
        try:
            tabela = portlet.find_element(By.XPATH, estrategia)
            estrategias_linhas = [
                ".//tr[td and not(contains(@class, 'header'))]",
                ".//tr[td]",
                ".//div[contains(@class, 'row') and .//a]"
            ]
            
            for est_linha in estrategias_linhas:
                try:
                    linhas = tabela.find_elements(By.XPATH, est_linha)
                    if linhas:
                        print(f"Tabela encontrada com {len(linhas)} chamados.")
                        return tabela, linhas
                except:
                    continue
                    
        except Exception:
            continue
    
    print("Nenhuma tabela de chamados encontrada.")
    return None, []

def encontrar_botao_por_seletor(driver, seletor, nome_botao, timeout=5):
    """Encontra um botão usando o seletor configurado"""
    try:
        if seletor.startswith("//"):
            botao = WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((By.XPATH, seletor))
            )
        else:
            botao = WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((By.ID, seletor))
            )
        return botao
    except:
        print(f"Botão {nome_botao} não encontrado com o seletor configurado.")
        return None

def selecionar_opcao_por_texto(driver, texto_opcao):
    """Seleciona uma opção de radio button pelo texto"""
    estrategias = [
        f"//label[contains(text(), '{texto_opcao}')]",
        f"//*[contains(text(), '{texto_opcao}')]",
        f"//input[@type='radio' and following-sibling::*[contains(text(), '{texto_opcao}')]]"
    ]
    
    for estrategia in estrategias:
        try:
            elemento = driver.find_element(By.XPATH, estrategia)
            
            if elemento.tag_name.lower() == 'label':
                radio_id = elemento.get_attribute("for")
                if radio_id:
                    radio_input = driver.find_element(By.ID, radio_id)
                    if not radio_input.is_selected():
                        radio_input.click()
                        return True
            elif elemento.tag_name.lower() == 'input':
                if not elemento.is_selected():
                    elemento.click()
                    return True
                    
        except Exception:
            continue
    
    return False

def automatizar_chamados():
    """Função principal de automação"""
    print("=== AUTOMAÇÃO DE CHAMADOS ===")
    
    # Carrega configurações
    config = carregar_configuracao()
    if not config:
        return
    
    # Configurações do sistema
    url_inicial = config.get('SISTEMA', 'url_inicial')
    titulo_bloco = config.get('SISTEMA', 'titulo_bloco_atividades')
    timeout_padrao = config.getint('SISTEMA', 'timeout_padrao')
    
    # Seletores
    seletor_botao_acao = config.get('SELETORES', 'botao_acao')
    seletor_botao_home = config.get('SELETORES', 'botao_home')
    texto_tomar_posse = config.get('SELETORES', 'opcao_tomar_posse')
    
    # Intervalos
    intervalo_verificacao = config.getint('CONFIGURACOES', 'intervalo_verificacao')
    intervalo_sem_chamados = config.getint('CONFIGURACOES', 'intervalo_sem_chamados')
    
    # Inicializa driver
    caminho_driver = encontrar_edge_driver()
    if not caminho_driver:
        print("EdgeDriver não encontrado. Coloque o msedgedriver.exe na pasta do script.")
        return

    options = Options()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    service = Service(caminho_driver)
    driver = webdriver.Edge(service=service, options=options)

    try:
        driver.get(url_inicial)
        print("Faça login manualmente, depois pressione Enter aqui para continuar...")
        input()

        while True:
            portlet = encontrar_bloco_atividades(driver, titulo_bloco)
            if not portlet:
                print(f"Bloco '{titulo_bloco}' não encontrado. Atualizando página em {intervalo_sem_chamados} segundos...")
                time.sleep(intervalo_sem_chamados)
                driver.refresh()
                continue

            tabela, linhas = encontrar_tabela_chamados(portlet)
            if not linhas:
                print("Nenhum chamado disponível. Aguardando...")
                time.sleep(intervalo_verificacao)
                continue

            print(f"Chamados disponíveis: {len(linhas)}. Processando...")

            try:
                fechar_mensagem_ok(driver)
                
                # Clica no primeiro chamado
                primeiro_chamado = linhas[0]
                link_chamado = primeiro_chamado.find_elements(By.TAG_NAME, "a")
                if link_chamado:
                    WebDriverWait(driver, timeout_padrao).until(EC.element_to_be_clickable(link_chamado[0]))
                    link_chamado[0].click()
                    print("Chamado selecionado.")
                else:
                    raise Exception("Não foi possível selecionar o chamado.")

                time.sleep(2)

                # Clica no botão de ação
                botao_acao = encontrar_botao_por_seletor(driver, seletor_botao_acao, "ação")
                if botao_acao:
                    botao_acao.click()
                    print("Botão de ação clicado.")
                else:
                    raise Exception("Botão de ação não encontrado")

                time.sleep(2)

                # Seleciona opção
                if selecionar_opcao_por_texto(driver, texto_tomar_posse):
                    print(f"Opção '{texto_tomar_posse}' selecionada.")

                time.sleep(1)

                # Clica OK
                botoes_ok = driver.find_elements(By.XPATH, "//button[contains(text(), 'OK')]")
                if botoes_ok:
                    botoes_ok[0].click()
                    print("Chamado processado com sucesso!")
                else:
                    print("Botão OK não encontrado.")

                time.sleep(2)
                fechar_mensagem_ok(driver)

                # Volta para home
                botao_home = encontrar_botao_por_seletor(driver, seletor_botao_home, "home")
                if botao_home:
                    botao_home.click()
                    print("Voltando à página inicial.")

                time.sleep(intervalo_verificacao)
                
            except Exception as e:
                print(f"Erro no processamento: {e}")
                time.sleep(intervalo_verificacao)
                continue
            
    except KeyboardInterrupt:
        print("\nPrograma interrompido pelo usuário.")
    except Exception as e:
        print(f"\n[ERRO FATAL] {e}")
    finally:
        driver.quit()

if __name__ == "__main__":
    mostrar_instrucoes()
    try:
        automatizar_chamados()
    except Exception as e:
        print(f"\n[ERRO FATAL] {e}")
    input("\nPressione Enter para sair...")
