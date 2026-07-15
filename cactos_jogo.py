import os
import json
import random
from ursina import *

class Cacto:
    def __init__(self, nome_cientifico, caminho_modelo, textura, escala=10.0, offset=(0,0,0)):
        self.nome_cientifico = nome_cientifico
        self.caminho_modelo = caminho_modelo
        self.textura = textura
        self.escala = escala
        self.offset = offset

class CameraOrbital(Entity):
    def __init__(self):
        super().__init__()
        camera.parent = self
        camera.position = (0, 0, -15) 
        
    def update(self):
        if mouse.right:
            self.rotation_y += mouse.velocity[0] * 150
            self.rotation_x -= mouse.velocity[1] * 150

        if mouse.left and not mouse.hovered_entity:
            camera.x -= mouse.velocity[0] * 5
            camera.y -= mouse.velocity[1] * 5

    def input(self, key):
        if key == 'scroll up':
            camera.z += 0.5
        elif key == 'scroll down':
            camera.z -= 0.5
            
    def destruir(self):
        camera.parent = scene
        destroy(self)

class Visualizador3D(Entity):
    def __init__(self, cacto, banco_dados, voltar_callback):
        super().__init__(parent=scene) 
        self.cacto = cacto
        self.voltar_callback = voltar_callback
        
        self.cor_fundo_antiga = window.color
        window.color = color.black
        
        self.modelo = Entity(
            parent=self, 
            model=cacto.caminho_modelo, 
            texture=cacto.textura,
            scale=cacto.escala,
            position=cacto.offset
        ) 
        
        self.camera_controle = CameraOrbital()
        
        self.ui = Entity(parent=camera.ui)
        self.texto_titulo = Text(parent=self.ui, text=cacto.nome_cientifico, y=0.45, scale=2, origin=(0,0), color=color.lime)
        
        self.btn_voltar = Button(parent=self.ui, text='Voltar', y=-0.45, scale=(0.2, 0.05), color=color.red)
        self.btn_voltar.on_click = self.voltar

        dados = banco_dados.get(cacto.nome_cientifico, {})
        texto_esq = dados.get("esquerda", "Informação não cadastrada no JSON.")
        texto_dir = dados.get("direita", "")

        self.ui_texto_esq = Text(parent=self.ui, text=texto_esq, x=-0.85, y=0.35, origin=(-0.5, 0.5))
        self.ui_texto_esq.wordwrap = 35
        
        self.ui_texto_dir = Text(parent=self.ui, text=texto_dir, x=0.35, y=0.35, origin=(-0.5, 0.5))
        if texto_dir.strip():
            self.ui_texto_dir.wordwrap = 35

    def voltar(self):
        window.color = self.cor_fundo_antiga
        self.camera_controle.destruir()
        
        camera.position = (0, 0, -20)
        camera.rotation = (0, 0, 0)
        
        destroy(self.ui)
        destroy(self)
        self.voltar_callback()

class Catalogo(Entity):
    def __init__(self, titulo_local, lista_cactos, abrir_cacto_callback, voltar_mapa_callback):
        super().__init__(parent=camera.ui)
        self.abrir_cacto_callback = abrir_cacto_callback
        self.voltar_mapa_callback = voltar_mapa_callback
        
        self.fundo = Entity(parent=self, model='quad', scale=(2, 2), color=color.dark_gray)
        self.titulo = Text(parent=self, text=f"Catálogo - {titulo_local}", y=0.4, scale=2, origin=(0,0))
        
        self.cards = []
        colunas = 4 
        
        for i, cacto in enumerate(lista_cactos):
            linha = i // colunas
            coluna = i % colunas
            x_pos = -0.6 + (coluna * 0.4)
            y_pos = 0.15 - (linha * 0.45)
            
            btn = Button(parent=self, text=cacto.nome_cientifico, position=(x_pos, y_pos), scale=(0.3, 0.4), color=color.gray)
            btn.on_click = Func(self.clicar_card, cacto)
            self.cards.append(btn)
            
        self.btn_voltar_mapa = Button(parent=self, text='Voltar ao Mapa', y=-0.45, scale=(0.3, 0.05), color=color.red)
        self.btn_voltar_mapa.on_click = self.voltar_mapa

    def clicar_card(self, cacto):
        self.enabled = False
        self.abrir_cacto_callback(cacto)
        
    def voltar_mapa(self):
        self.enabled = False
        self.voltar_mapa_callback()

class MapaJardim(Entity):
    def __init__(self, imagem_mapa, abrir_catalogo_callback):
        super().__init__(parent=scene)
        self.abrir_catalogo_callback = abrir_catalogo_callback
        
        tex = load_texture(imagem_mapa)
        self.w_img = tex.width if tex else 1920
        self.h_img = tex.height if tex else 1080
        self.razao_aspecto_mapa = self.w_img / self.h_img
        
        camera.orthographic = True
        camera.fov = 10 
        
        self.mapa = Entity(parent=self, model='quad', texture=tex, scale=(10 * self.razao_aspecto_mapa, 10), collider='box')
        
        self.marcadores = []
        
        self.criar_marcador("Banco de Sementes", 'banco_de_sementes.png', 312.5, 210)
        self.criar_marcador("Cactário", 'cactario.png', 1530, 795)

    def criar_marcador(self, nome_local, ficheiro_icone, centro_x_px, centro_y_px):
        icone_tex = load_texture(ficheiro_icone)
        
        # Sistema de fallback caso a imagem falhe, seja apagada ou movida de pasta
        if not icone_tex:
            print(f"AVISO: O ficheiro '{ficheiro_icone}' não foi encontrado. A utilizar marcador de emergência.")
            cor_marcador = color.red
            w_ic, h_ic = 100, 100 
        else:
            cor_marcador = color.white
            w_ic = icone_tex.width
            h_ic = icone_tex.height
            
        razao_icone = w_ic / h_ic
        
        base_y = 0.065
        base_x = base_y * (razao_icone / self.razao_aspecto_mapa)
        
        escala_base = (base_x, base_y)
        escala_ampliada = (base_x * 1.2, base_y * 1.2)
        
        # Bloqueia a posição de forma matemática para nunca ultrapassar os limites físicos do mapa (-0.48 a 0.48)
        rel_x = max(-0.48, min(0.48, (centro_x_px / self.w_img) - 0.5))
        rel_y = max(-0.48, min(0.48, 0.5 - (centro_y_px / self.h_img)))
        
        marcador = Entity(parent=self.mapa, model='quad', texture=icone_tex, transparent=True, color=cor_marcador,
                          position=(rel_x, rel_y, -0.01), scale=escala_base, collider='box')
        
        marcador.on_mouse_enter = Func(self.ampliar_icone, marcador, escala_ampliada)
        marcador.on_mouse_exit = Func(self.restaurar_icone, marcador, escala_base, cor_marcador)
        marcador.on_click = Func(self.ir_para_catalogo, nome_local, marcador, escala_base, cor_marcador)
        
        self.marcadores.append(marcador)

    def ampliar_icone(self, marcador, escala_ampliada):
        marcador.scale = escala_ampliada
        marcador.color = color.lime

    def restaurar_icone(self, marcador, escala_base, cor_original):
        marcador.scale = escala_base
        marcador.color = cor_original 
        
    def ir_para_catalogo(self, nome_local, marcador, escala_base, cor_original):
        camera.orthographic = False
        self.restaurar_icone(marcador, escala_base, cor_original)
        self.abrir_catalogo_callback(nome_local)

class AppCactario:
    def __init__(self):
        self.app = Ursina()
        window.fullscreen = True
        
        # Carregamento de dados...
        self.banco_dados = self.carregar_json()
        self.locais_cactos = {
            "Banco de Sementes": self.varrer_pasta_modelos("modelos/banco_de_sementes"),
            "Cactário": self.varrer_pasta_modelos("modelos/cactario")
        }
        
        # Flattened list para wallpaper
        self.todos_cactos = self.locais_cactos["Banco de Sementes"] + self.locais_cactos["Cactário"]
        
        self.mapa = MapaJardim('mapa_jardim_botanico.png', self.mostrar_catalogo)
        
        # Botão Wallpaper
        self.btn_wallpaper = Button(parent=camera.ui, text='Modo Wallpaper', position=(-0.7, 0.45), scale=(0.2, 0.05), color=color.orange)
        self.btn_wallpaper.on_click = self.iniciar_wallpaper
        self.wallpaper_ativo = False
        self.wallpaper_task = None

        self.catalogo = None
        self.visualizador = None

    def carregar_json(self):
        try:
            with open('dados_cactos.json', 'r', encoding='utf-8') as f: return json.load(f)
        except: return {}

    def varrer_pasta_modelos(self, caminho_base):
        lista_cactos = []
        if not os.path.exists(caminho_base):
            print(f"Aviso: A pasta '{caminho_base}' não existe. O catálogo ficará vazio.")
            return lista_cactos
            
        for pasta in os.listdir(caminho_base):
            caminho_pasta = os.path.join(caminho_base, pasta)
            if os.path.isdir(caminho_pasta):
                partes = pasta.split('_')
                if len(partes) > 1:
                    nome_cientifico = partes[0].capitalize() + " " + " ".join(partes[1:]).lower()
                else:
                    nome_cientifico = pasta.capitalize()
                
                caminho_obj = f"{caminho_pasta}/3DModel.obj"
                caminho_jpg = f"{caminho_pasta}/3DModel.jpg"
                
                lista_cactos.append(Cacto(nome_cientifico, caminho_obj, caminho_jpg, escala=10.0, offset=(0, 0, 0)))
                
        return lista_cactos
	

    def iniciar_wallpaper(self):
        if self.wallpaper_ativo:
            self.parar_wallpaper()
        else:
            self.wallpaper_ativo = True
            self.btn_wallpaper.text = "Sair Wallpaper"
            self.mapa.enabled = False
            # Criação de um loop seguro
            self.wallpaper_task = Sequence(
                Func(self.trocar_cacto_aleatorio),
                Wait(120),
                loop=True
            )
            self.wallpaper_task.start()

    def ciclo_wallpaper(self):
        if not self.wallpaper_ativo:
            return
            
        self.trocar_cacto_aleatorio()
        # Agenda a próxima troca em 120 segundos
        self.wallpaper_task = invoke(self.ciclo_wallpaper, delay=120)

    def parar_wallpaper(self):
        self.wallpaper_ativo = False
        self.btn_wallpaper.text = "Modo Wallpaper"
        
        # Correção: O método correto para parar uma Sequence é .kill()
        if hasattr(self, 'wallpaper_task') and self.wallpaper_task:
            self.wallpaper_task.kill()
            
        if self.visualizador: 
            destroy(self.visualizador)
        
        self.mapa.enabled = True

    def trocar_cacto_aleatorio(self):
        cacto = random.choice(self.todos_cactos)
        if self.visualizador: 
            destroy(self.visualizador)
        # Passa 'None' para voltar_callback para não interferir na navegação do wallpaper
        self.visualizador = Visualizador3D(cacto, self.banco_dados, self.parar_wallpaper)
        self.visualizador.btn_voltar.text = "Sair"


    def mostrar_catalogo(self, nome_local):
        self.mapa.enabled = False 
        
        if self.catalogo:
            destroy(self.catalogo)
            
        cactos_do_local = self.locais_cactos.get(nome_local, [])
        self.catalogo = Catalogo(nome_local, cactos_do_local, self.mostrar_visualizador, self.voltar_para_mapa)
        self.catalogo.enabled = True

    def mostrar_visualizador(self, cacto):
        self.visualizador = Visualizador3D(cacto, self.banco_dados, self.voltar_do_visualizador)

    def voltar_do_visualizador(self):
        self.catalogo.enabled = True

    def voltar_para_mapa(self):
        camera.orthographic = True
        self.mapa.enabled = True 

    def run(self):
        self.app.run()

if __name__ == '__main__':
    jogo = AppCactario()
    jogo.run()