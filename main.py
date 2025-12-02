import os
import pygame
from random import randint, choice
from sys import exit
import neat

pygame.init()

# configs
largura = 900
altura = 500
tela = pygame.display.set_mode((largura, altura))
pygame.display.set_caption("IA jogando Super Mario")
clock = pygame.time.Clock()

# config ia
ia_jogando = True
geracao = 0

base = 400
velocidade_base = 7
MAX_PULOS = 2
PENALIDADE_COLISAO_TOPO = 5
PENALIDADE_COLISAO_FRENTE = 30
PENALIDADE_PULO = PENALIDADE_COLISAO_TOPO * 0.15

# quantas vezes o jogo vai reiniciar no modo humano
AUTO_RESTARTS = 10
reinicios_restantes = AUTO_RESTARTS

# fontes
fonte_score = pygame.font.SysFont(None, 28)
fonte_game_over = pygame.font.SysFont(None, 60)


class Objetos:
    def __init__(self):
        self.fundo_img = pygame.transform.scale(
            pygame.image.load(os.path.join("imgs", "fundo.png")).convert_alpha(),
            (largura, altura),
        )

        self.chao_img = pygame.transform.scale(
            pygame.image.load(os.path.join("imgs", "chao.jpg")).convert_alpha(),
            (900, 50),
        )
        self.chao_y = 450
        self.chao_largura = self.chao_img.get_width()

        self.chao_x1 = 0
        self.chao_x2 = self.chao_largura

        self.cano_img = pygame.transform.scale(
            pygame.image.load(os.path.join("imgs", "cano.png")).convert_alpha(), (45, 50)
        )
        self.plantas_img = pygame.transform.scale(
            pygame.image.load(os.path.join("imgs", "plantas.png")).convert_alpha(), (80, 50)
        )

        self.casco_frames = [
            pygame.transform.scale(
                pygame.image.load(os.path.join("imgs", "casco1.png")).convert_alpha(),
                (30, 30),
            ),
            pygame.transform.scale(
                pygame.image.load(os.path.join("imgs", "casco2.png")).convert_alpha(),
                (30, 30),
            ),
            pygame.transform.scale(
                pygame.image.load(os.path.join("imgs", "casco3.png")).convert_alpha(),
                (30, 30),
            ),
        ]
        self.frame_index = 0
        self.frame_timer = 0

    def update_chao(self, vel):
        self.chao_x1 -= vel
        self.chao_x2 -= vel

        if self.chao_x1 <= -self.chao_largura:
            self.chao_x1 = self.chao_x2 + self.chao_largura
        if self.chao_x2 <= -self.chao_largura:
            self.chao_x2 = self.chao_x1 + self.chao_largura

    def draw_chao_fundo(self, surface):
        surface.blit(self.fundo_img, (0, 0))
        surface.blit(self.chao_img, (self.chao_x1, self.chao_y))
        surface.blit(self.chao_img, (self.chao_x2, self.chao_y))

    def get_casco_frame(self):
        self.frame_timer += 1
        if self.frame_timer >= 10:
            self.frame_index = (self.frame_index + 1) % len(self.casco_frames)
            self.frame_timer = 0
        return self.casco_frames[self.frame_index]


class Player:
    def __init__(self):
        self.img_parado = pygame.transform.scale(
            pygame.image.load(os.path.join("imgs", "stop.png")).convert_alpha(), (50, 50)
        )
        self.img_pulo = pygame.transform.scale(
            pygame.image.load(os.path.join("imgs", "jump1.png")).convert_alpha(), (50, 50)
        )

        self.frames_corrida = [
            pygame.transform.scale(
                pygame.image.load(os.path.join("imgs", "run1.png")).convert_alpha(),
                (50, 50),
            ),
            self.img_parado,
        ]
        self.corrida_index = 0
        self.corrida_timer = 0

        self.frames_morte = [
            pygame.transform.scale(
                pygame.image.load(os.path.join("imgs", "over1.png")).convert_alpha(),
                (50, 50),
            ),
            pygame.transform.scale(
                pygame.image.load(os.path.join("imgs", "over2.png")).convert_alpha(),
                (50, 50),
            ),
        ]
        self.morte_index = 0
        self.morte_timer = 0

        self.x = 100
        self.y = base
        self.vel_y = 0

        self.no_chao = True
        self.morto = False
        self.estado = "correndo"

        self.jump_count = 0
        self.max_pulos = MAX_PULOS

        self.rect = pygame.Rect(self.x, self.y, 50, 50)
        self.prev_rect = self.rect.copy()

    def update(self):
        self.prev_rect = self.rect.copy()
        if self.morto:
            self.morte_timer += 1
            if self.morte_timer >= 20 and self.morte_index < len(self.frames_morte) - 1:
                self.morte_index += 1
                self.morte_timer = 0
            return

        self.vel_y += 1
        self.y += self.vel_y

        if self.y >= base:
            self.y = base
            self.vel_y = 0
            self.no_chao = True
            self.estado = "correndo"
            self.jump_count = 0
        else:
            self.no_chao = False
            self.estado = "pulando"

        if self.estado == "correndo":
            self.corrida_timer += 1
            if self.corrida_timer >= 10:
                self.corrida_index = (self.corrida_index + 1) % len(self.frames_corrida)
                self.corrida_timer = 0

        self.rect.topleft = (self.x, self.y)

    def pular(self):
        if self.morto:
            return False

        if self.no_chao:
            self.vel_y = -20
            self.no_chao = False
            self.estado = "pulando"
            self.jump_count = 1
            return True
        elif self.jump_count < self.max_pulos:
            self.vel_y = -20
            self.y -= 10
            self.estado = "pulando"
            self.jump_count += 1
            return True
        return False

    def morrer(self):
        self.morto = True
        self.estado = "morto"
        self.morte_index = 0
        self.morte_timer = 0
        self.vel_y = 0
        self.jump_count = 0

    def get_rect(self):
        return self.rect

    def draw(self, surface):
        if self.morto:
            img = self.frames_morte[self.morte_index]
            if self.morte_index == len(self.frames_morte) - 1:
                surface.blit(img, (self.rect.x, self.rect.y + 15))
            else:
                surface.blit(img, self.rect.topleft)
        else:
            if self.estado == "pulando":
                img = self.img_pulo
            else:
                img = self.frames_corrida[self.corrida_index]
            surface.blit(img, self.rect.topleft)


def calcular_dificuldade(score):
    if score > 20:
        return 10, 50, 100, 2
    return velocidade_base, 80, 150, 1


def obter_inimigo_mais_proximo(player, inimigos):
    if not inimigos:
        return None, None
    jogador_x = player.get_rect().x
    candidatos = [item for item in inimigos if item[0].right >= jogador_x]
    if not candidatos:
        candidatos = inimigos
    candidatos.sort(key=lambda item: item[0].x)
    return candidatos[0]


def calcular_entrada_rede(player, proximo_rect):
    if proximo_rect is None:
        return (1.0, 0.0)
    distancia = proximo_rect.x - player.get_rect().x
    distancia_norm = max(0, distancia) / largura
    altura_norm = proximo_rect.height / 100.0
    return (distancia_norm, altura_norm)


def atualizar_inimigos(inimigos, velocidade):
    atualizados = []
    for rect, tipo in inimigos:
        deslocamento = velocidade + 6 if tipo == "casco" else velocidade
        rect.x -= deslocamento
        if rect.x > -100:
            atualizados.append((rect, tipo))
    return atualizados


def desenhar_inimigos(inimigos, objetos):
    for rect, tipo in inimigos:
        if tipo == "cano":
            tela.blit(objetos.cano_img, (rect.x, rect.y))
        elif tipo == "planta":
            tela.blit(objetos.plantas_img, (rect.x, rect.y))
        else:
            tela.blit(objetos.get_casco_frame(), (rect.x, rect.y))


def rodada_humana():
    objetos = Objetos()
    player = Player()
    inimigos = []
    tempo_spawn = 0
    start_time = pygame.time.get_ticks()
    game_over = False
    game_over_timer = 0

    while True:
        clock.tick(60)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()
            if not game_over and event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                player.pular()

        tempo_atual = pygame.time.get_ticks()
        score = (tempo_atual - start_time) // 1000
        velocidade_atual, spawn_min, spawn_max, inimigos_por_spawn = calcular_dificuldade(score)

        if not game_over:
            tempo_spawn += 1
            if tempo_spawn > randint(spawn_min, spawn_max):
                for i in range(inimigos_por_spawn):
                    tipo = choice(["cano", "planta", "casco"])
                    offset = i * randint(60, 140) if inimigos_por_spawn > 1 else 0
                    x_spawn = largura + offset

                    if tipo == "cano":
                        novo_rect = pygame.Rect(x_spawn, base, 45, 50)
                    elif tipo == "planta":
                        novo_rect = pygame.Rect(x_spawn, base, 80, 50)
                    else:
                        novo_rect = pygame.Rect(x_spawn, base + 15, 30, 30)
                    inimigos.append((novo_rect, tipo))

                tempo_spawn = 0

            inimigos = atualizar_inimigos(inimigos, velocidade_atual)
            player.update()

        objetos.update_chao(velocidade_atual)

        if not game_over:
            mario_rect = player.get_rect()
            for rect, tipo in inimigos:
                if mario_rect.colliderect(rect):
                    player.morrer()
                    game_over = True
                    game_over_timer = 0
                    break

        tela.fill((30, 30, 30))
        objetos.draw_chao_fundo(tela)
        player.draw(tela)
        desenhar_inimigos(inimigos, objetos)

        texto_score = fonte_score.render(f"Score: {score}", True, (255, 255, 255))
        tela.blit(texto_score, (10, 10))

        if game_over:
            texto = fonte_game_over.render("GAME OVER", True, (255, 255, 255))
            tela.blit(texto, (largura // 2 - texto.get_width() // 2, 100))
            game_over_timer += 1
            if game_over_timer > 60:
                return

        pygame.display.flip()


def jogar_humano():
    global reinicios_restantes
    reinicios_restantes = AUTO_RESTARTS
    while reinicios_restantes > 0:
        rodada_humana()
        reinicios_restantes -= 1


def main(genomas, config):
    global geracao
    geracao += 1

    objetos = Objetos()
    redes = []
    lista_genomas = []
    players = []

    for _, genoma in genomas:
        rede = neat.nn.FeedForwardNetwork.create(genoma, config)
        redes.append(rede)
        genoma.fitness = 0.0
        lista_genomas.append(genoma)
        players.append(Player())

    inimigos = []
    tempo_spawn = 0
    start_time = pygame.time.get_ticks()
    last_score = 0
    score = 0

    while True:
        clock.tick(60)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()

        if len(players) == 0:
            break

        tempo_atual = pygame.time.get_ticks()
        score = (tempo_atual - start_time) // 1000
        velocidade_atual, spawn_min, spawn_max, inimigos_por_spawn = calcular_dificuldade(score)

        if score > last_score:
            incremento = score - last_score
            for idx in range(len(players)):
                lista_genomas[idx].fitness += incremento
            last_score = score

        tempo_spawn += 1
        if tempo_spawn > randint(spawn_min, spawn_max):
            for i in range(inimigos_por_spawn):
                tipo = choice(["cano", "planta", "casco"])
                offset = i * randint(60, 140) if inimigos_por_spawn > 1 else 0
                x_spawn = largura + offset

                if tipo == "cano":
                    novo_rect = pygame.Rect(x_spawn, base, 45, 50)
                elif tipo == "planta":
                    novo_rect = pygame.Rect(x_spawn, base, 80, 50)
                else:
                    novo_rect = pygame.Rect(x_spawn, base + 15, 30, 30)
                inimigos.append((novo_rect, tipo))

            tempo_spawn = 0

        inimigos = atualizar_inimigos(inimigos, velocidade_atual)
        objetos.update_chao(velocidade_atual)

        for idx, player in enumerate(players):
            proximo_rect, _ = obter_inimigo_mais_proximo(player, inimigos)
            entradas = calcular_entrada_rede(player, proximo_rect)
            saida = redes[idx].activate(entradas)
            if saida[0] > 0.5 and player.pular():
                lista_genomas[idx].fitness -= PENALIDADE_PULO

        for idx, player in enumerate(players):
            player.update()
            lista_genomas[idx].fitness += 0.01

        indices_remover = []
        for idx, player in enumerate(players):
            mario_rect = player.get_rect()
            morreu = False
            for rect, tipo in inimigos:
                if mario_rect.colliderect(rect):
                    prev_rect = player.prev_rect
                    colisao_por_cima = prev_rect.bottom <= rect.top + 5 and player.vel_y >= 0
                    penalidade = PENALIDADE_COLISAO_TOPO if colisao_por_cima else PENALIDADE_COLISAO_FRENTE
                    lista_genomas[idx].fitness -= penalidade
                    morreu = True
                    break
            if morreu:
                indices_remover.append(idx)

        for idx in reversed(indices_remover):
            players.pop(idx)
            redes.pop(idx)
            lista_genomas.pop(idx)

        tela.fill((30, 30, 30))
        objetos.draw_chao_fundo(tela)
        for player in players:
            player.draw(tela)
        desenhar_inimigos(inimigos, objetos)

        texto_score = fonte_score.render(f"Score: {score}", True, (255, 255, 255))
        tela.blit(texto_score, (10, 10))
        texto_gen = fonte_score.render(f"Geracao: {geracao}", True, (255, 255, 0))
        tela.blit(texto_gen, (10, 35))
        texto_vivos = fonte_score.render(f"Vivos: {len(players)}", True, (0, 255, 0))
        tela.blit(texto_vivos, (10, 60))

        pygame.display.flip()


if __name__ == "__main__":
    if ia_jogando:
        caminho_config = os.path.join(os.path.dirname(__file__), "config.txt")
        config = neat.config.Config(
            neat.DefaultGenome,
            neat.DefaultReproduction,
            neat.DefaultSpeciesSet,
            neat.DefaultStagnation,
            caminho_config,
        )

        populacao = neat.Population(config)
        populacao.add_reporter(neat.StdOutReporter(True))
        populacao.add_reporter(neat.StatisticsReporter())
        populacao.run(main, 50)
    else:
        jogar_humano()

    pygame.quit()
    exit()
