"""Je viens de finir mon tout premier jeu appélé Albator — petit jeu d'avion WWI en 2D avec Pygame / SDL.

Installation : python -m pip install pygame
Lancement    : python jeu_avion_ww1.py

Les graphismes et les sons sont générés au lancement : aucun fichier
image ou audio supplémentaire n'est nécessaire. Clavier, souris et joystick
sont pris en charge. Le MIDI est initialisé lorsqu'un périphérique est présent.
"""

import math
import random
import struct
import sys
from array import array

import pygame


LARGEUR, HAUTEUR = 900, 650
FPS = 60
CIEL = (100, 166, 205)
CREME = (236, 222, 183)
ENCRE = (29, 39, 43)


def son_tonalite(frequence, duree, volume=0.2, forme="sin"):
    """Fabrique un son PCM sans fichier externe (nécessite le mixer SDL)."""
    taux = 22050
    n = max(1, int(taux * duree))
    echantillons = array("h")
    for i in range(n):
        t = i / taux
        enveloppe = min(1.0, t * 30, (duree - t) * 12)
        phase = 2 * math.pi * frequence * t
        if forme == "bruit":
            valeur = random.uniform(-1, 1)
        elif forme == "carre":
            valeur = 1 if math.sin(phase) >= 0 else -1
        else:
            valeur = math.sin(phase)
        echantillons.append(int(32767 * volume * max(0, enveloppe) * valeur))
    return pygame.mixer.Sound(buffer=echantillons.tobytes())


def creer_moteur():
    """Boucle moteur avec harmoniques et légère modulation."""
    taux, duree = 22050, 1.0
    n = int(taux * duree)
    echantillons = array("h")
    for i in range(n):
        t = i / taux
        phase = 2 * math.pi * (72 * t + 3 * math.sin(2 * math.pi * 2 * t))
        v = math.sin(phase) * 0.55 + math.sin(phase * 2) * 0.22
        v += random.uniform(-0.12, 0.12)
        echantillons.append(int(32767 * 0.20 * v))
    return pygame.mixer.Sound(buffer=echantillons.tobytes())


def creer_musique():
    """Courte marche instrumentale générée en PCM, jouée en boucle."""
    taux = 22050
    notes = [392, 494, 587, 494, 440, 523, 659, 523,
             392, 494, 587, 784, 659, 587, 494, 440]
    pas = 0.20
    mono = array("h")
    for note in notes:
        longueur = int(taux * pas)
        for i in range(longueur):
            t = i / taux
            env = min(1, t * 35, (pas - t) * 18)
            fond = math.sin(2 * math.pi * (note / 2) * t) * 0.24
            melodie = math.sin(2 * math.pi * note * t) * 0.72
            mono.append(int(32767 * 0.12 * max(0, env) * (fond + melodie)))
    return pygame.mixer.Sound(buffer=mono.tobytes())


def polygone_avion(surface, x, y, echelle, couleur, joueur=False):
    """Silhouette vue de dos : fuselage, ailes et empennage."""
    def pts(coords):
        return [(int(x + px * echelle), int(y + py * echelle)) for px, py in coords]

    contour = (32, 34, 31)
    # Ailes biplan avec haubans visibles.
    aile = [(-1, -3), (-25, -14), (-31, -11), (-29, -5), (-8, 2),
            (-8, 10), (-24, 14), (-26, 18), (-5, 17), (0, 13),
            (5, 17), (26, 18), (24, 14), (8, 10), (8, 2),
            (29, -5), (31, -11), (25, -14), (1, -3)]
    pygame.draw.polygon(surface, contour, pts(aile))
    pygame.draw.polygon(surface, couleur, pts([(0, -2), (-23, -11), (-27, -9),
        (-24, -6), (-7, 3), (-7, 10), (-21, 14), (-4, 14), (0, 11),
        (4, 14), (21, 14), (7, 10), (7, 3), (24, -6), (27, -9),
        (23, -11), (0, -2)]))
    fuselage = [(-5, 10), (-4, -11), (-2, -21), (0, -25), (2, -21),
                (4, -11), (5, 10), (0, 15)]
    pygame.draw.polygon(surface, contour, pts(fuselage))
    pygame.draw.polygon(surface, (104, 76, 49) if joueur else (93, 63, 50),
                        pts([(-3, 9), (-2, -12), (0, -21), (2, -12), (3, 9), (0, 12)]))
    # Cocarde et haubans.
    cocarde_y = y + int(5 * echelle)
    pygame.draw.circle(surface, (222, 217, 191), (int(x), cocarde_y), max(2, int(4 * echelle)))
    pygame.draw.circle(surface, (177, 57, 45), (int(x), cocarde_y), max(1, int(2 * echelle)))
    for s in (-1, 1):
        pygame.draw.line(surface, (229, 212, 164),
                         (int(x + s * 10 * echelle), int(y - 5 * echelle)),
                         (int(x + s * 5 * echelle), int(y + 9 * echelle)), max(1, int(echelle)))
    if joueur:
        # Hélice dessinée en rotation.
        a = pygame.time.get_ticks() / 70
        cx, cy = int(x), int(y - 25 * echelle)
        longueur = 9 * echelle
        pygame.draw.line(surface, (230, 225, 202),
                         (int(cx - math.cos(a) * longueur), int(cy - math.sin(a) * longueur)),
                         (int(cx + math.cos(a) * longueur), int(cy + math.sin(a) * longueur)),
                         max(1, int(2 * echelle)))


class Nuage:
    def __init__(self, aleatoire=True):
        self.x = random.randint(-80, LARGEUR + 80) if aleatoire else 0
        self.y = random.randint(35, 390)
        self.vitesse = random.uniform(18, 65)
        self.taille = random.uniform(0.6, 1.5)

    def update(self, dt):
        self.x -= self.vitesse * dt
        if self.x < -130:
            self.x = LARGEUR + 100
            self.y = random.randint(35, 390)

    def dessiner(self, surface):
        x, y, s = int(self.x), int(self.y), self.taille
        c = (230, 231, 222)
        pygame.draw.ellipse(surface, c, (x, y, int(90*s), int(22*s)))
        pygame.draw.ellipse(surface, c, (x+15, y-int(12*s), int(34*s), int(30*s)))
        pygame.draw.ellipse(surface, c, (x+39, y-int(17*s), int(37*s), int(35*s)))
        pygame.draw.ellipse(surface, c, (x+63, y-int(8*s), int(28*s), int(26*s)))


class Jeu:
    def __init__(self):
        pygame.init()  # Initialise les modules SDL disponibles via Pygame.
        pygame.joystick.init()
        self.midi_disponible = False
        try:
            pygame.midi.init()
            self.midi_disponible = pygame.midi.get_count() > 0
        except (pygame.error, AttributeError):
            pass  # Le MIDI est optionnel si aucun périphérique n'est installé.

        self.ecran = pygame.display.set_mode((LARGEUR, HAUTEUR), pygame.DOUBLEBUF)
        pygame.display.set_caption("Ailes d'acier — Escadrille 1918")
        self.horloge = pygame.time.Clock()
        self.actif = True
        try:
            pygame.freetype.init()
            self.police = pygame.freetype.SysFont("arial", 20)
            self.police_titre = pygame.freetype.SysFont("arial", 38, bold=True)
        except (pygame.error, AttributeError):
            self.police = self.police_titre = pygame.font.Font(None, 26)

        self.son_tir = son_tonalite(760, 0.09, 0.28, "carre")
        self.son_impact = son_tonalite(110, 0.38, 0.42, "bruit")
        self.son_moteur = creer_moteur()
        self.son_musique = creer_musique()
        self.canal_moteur = self.son_moteur.play(loops=-1)
        self.son_musique.set_volume(0.35)
        self.son_musique.play(loops=-1)
        pygame.mouse.set_visible(False)
        self.recommencer()

    def recommencer(self):
        self.joueur_x, self.joueur_y = LARGEUR // 2, HAUTEUR - 115
        self.vies, self.score = 3, 0
        self.balles, self.ennemis, self.explosions = [], [], []
        self.nuages = [Nuage() for _ in range(9)]
        self.temps_spawn = 0
        self.refroidissement_tir = 0
        self.termine = False
        self.invulnerable = 0

    def tirer(self):
        if self.refroidissement_tir <= 0 and not self.termine:
            self.balles.append([self.joueur_x, self.joueur_y - 26, 0])
            self.refroidissement_tir = 0.19
            self.son_tir.play()

    def exploser(self, x, y, taille=1):
        self.explosions.append([x, y, 0, taille])
        self.son_impact.play()

    def evenement(self, event):
        if event.type == pygame.QUIT:
            self.actif = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.actif = False
            elif event.key == pygame.K_SPACE:
                self.tirer()
            elif event.key == pygame.K_RETURN and self.termine:
                self.recommencer()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.tirer()
        elif event.type == pygame.JOYBUTTONDOWN and event.button == 0:
            self.tirer()

    def entree(self, dt):
        touches = pygame.key.get_pressed()
        dx = (touches[pygame.K_RIGHT] or touches[pygame.K_d]) - (touches[pygame.K_LEFT] or touches[pygame.K_q] or touches[pygame.K_a])
        dy = (touches[pygame.K_DOWN] or touches[pygame.K_s]) - (touches[pygame.K_UP] or touches[pygame.K_z] or touches[pygame.K_w])
        mx, my = pygame.mouse.get_rel()
        if pygame.mouse.get_pressed()[0]:
            self.tirer()
        self.joueur_x += dx * 300 * dt + mx * 0.8
        self.joueur_y += dy * 250 * dt + my * 0.8
        for i in range(pygame.joystick.get_count()):
            joystick = pygame.joystick.Joystick(i)
            if not joystick.get_init():
                joystick.init()
            if joystick.get_numaxes() >= 2:
                ax, ay = joystick.get_axis(0), joystick.get_axis(1)
                if abs(ax) > 0.12: self.joueur_x += ax * 300 * dt
                if abs(ay) > 0.12: self.joueur_y += ay * 250 * dt
        self.joueur_x = max(48, min(LARGEUR - 48, self.joueur_x))
        self.joueur_y = max(HAUTEUR * 0.53, min(HAUTEUR - 65, self.joueur_y))

    def actualiser(self, dt):
        self.entree(dt)
        self.refroidissement_tir -= dt
        self.invulnerable = max(0, self.invulnerable - dt)
        for nuage in self.nuages:
            nuage.update(dt)
        if not self.termine:
            self.temps_spawn += dt
            intervalle = max(0.48, 1.35 - self.score * 0.012)
            if self.temps_spawn >= intervalle:
                self.temps_spawn = 0
                ex = random.randint(70, LARGEUR - 70)
                self.ennemis.append([ex, -55, random.uniform(90, 155), random.uniform(-45, 45), random.uniform(0.8, 1.2)])
            for balle in self.balles[:]:
                balle[1] -= 540 * dt
                if balle[1] < -20: self.balles.remove(balle)
            for ennemi in self.ennemis[:]:
                ennemi[1] += ennemi[2] * dt
                ennemi[0] += ennemi[3] * dt
                if ennemi[0] < 45 or ennemi[0] > LARGEUR - 45: ennemi[3] *= -1
                for balle in self.balles[:]:
                    if abs(balle[0] - ennemi[0]) < 27 * ennemi[4] and abs(balle[1] - ennemi[1]) < 25 * ennemi[4]:
                        self.balles.remove(balle)
                        self.ennemis.remove(ennemi)
                        self.score += 100
                        self.exploser(ennemi[0], ennemi[1], ennemi[4])
                        break
                else:
                    if ennemi in self.ennemis and ennemi[1] > HAUTEUR + 40:
                        self.ennemis.remove(ennemi)
                    elif ennemi in self.ennemis and self.invulnerable <= 0 and math.hypot(ennemi[0]-self.joueur_x, ennemi[1]-self.joueur_y) < 38:
                        self.ennemis.remove(ennemi)
                        self.vies -= 1
                        self.invulnerable = 1.3
                        self.exploser(ennemi[0], ennemi[1], 0.8)
                        if self.vies <= 0: self.termine = True
        for explosion in self.explosions[:]:
            explosion[2] += dt
            if explosion[2] > 0.55: self.explosions.remove(explosion)

    def dessiner_fond(self):
        self.ecran.fill(CIEL)
        # Brume et horizon peint.
        pygame.draw.rect(self.ecran, (163, 195, 192), (0, 390, LARGEUR, 90))
        pygame.draw.rect(self.ecran, (115, 147, 125), (0, 470, LARGEUR, 180))
        pygame.draw.polygon(self.ecran, (91, 120, 103), [(0, 475), (150, 410), (300, 480), (480, 420), (670, 482), (810, 425), (900, 470), (900, 650), (0,650)])
        pygame.draw.polygon(self.ecran, (76, 104, 86), [(0, 525), (190, 455), (370, 530), (610, 455), (800, 535), (900, 490), (900,650), (0,650)])
        for nuage in self.nuages: nuage.dessiner(self.ecran)
        # Filetés de vitesse pour donner le mouvement de caméra arrière.
        tick = pygame.time.get_ticks() * 0.12
        for i in range(12):
            x = (i * 97 + int(tick)) % (LARGEUR + 80) - 40
            y = (i * 71 + int(tick * 1.8)) % 380 + 20
            pygame.draw.line(self.ecran, (190, 212, 208), (x, y), (x-10, y+23), 1)

    def texte(self, police, contenu, position, couleur=CREME, ancre=None):
        if hasattr(police, "render_to"):
            police.render_to(self.ecran, position, contenu, couleur)
        else:
            image = police.render(contenu, True, couleur)
            self.ecran.blit(image, position)

    def dessiner(self):
        self.dessiner_fond()
        for x, y, _ in self.balles:
            pygame.draw.line(self.ecran, (255, 238, 154), (int(x), int(y)), (int(x), int(y-15)), 4)
            pygame.draw.line(self.ecran, (255, 255, 224), (int(x), int(y)), (int(x), int(y-10)), 1)
        for x, y, _, _, echelle in self.ennemis:
            polygone_avion(self.ecran, x, y, echelle, (128, 135, 111))
        for x, y, temps, taille in self.explosions:
            ratio = temps / 0.55
            rayon = int((9 + ratio * 35) * taille)
            if rayon > 0:
                couleur = (255, int(220*(1-ratio)), 70)
                pygame.draw.circle(self.ecran, couleur, (int(x), int(y)), rayon, max(1, int(5*(1-ratio))))
                pygame.draw.circle(self.ecran, (255, 244, 183), (int(x), int(y)), max(1, rayon//3))
        if self.invulnerable <= 0 or int(pygame.time.get_ticks()/90) % 2 == 0:
            polygone_avion(self.ecran, self.joueur_x, self.joueur_y, 1.55, (185, 160, 111), True)
        pygame.draw.rect(self.ecran, (26, 34, 34), (15, 14, 235, 76), border_radius=5)
        pygame.draw.rect(self.ecran, (184, 155, 102), (15, 14, 235, 76), 2, border_radius=5)
        self.texte(self.police, f"SCORE  {self.score:06d}", (28, 25))
        self.texte(self.police, f"VIES   {'♥ ' * self.vies}", (28, 55), (227, 144, 124))
        self.texte(self.police, "ESPACE / CLIC / BOUTON 1 : TIR", (LARGEUR-330, 22), (246, 239, 211))
        self.texte(self.police, "ZQSD / FLÈCHES • SOURIS • JOYSTICK", (LARGEUR-330, 48), (246, 239, 211))
        if self.termine:
            voile = pygame.Surface((LARGEUR, HAUTEUR), pygame.SRCALPHA)
            voile.fill((12, 20, 25, 190))
            self.ecran.blit(voile, (0, 0))
            self.texte(self.police_titre, "APPAREIL ABATTU", (285, 250), (245, 221, 177))
            self.texte(self.police, f"Score final : {self.score}", (365, 315))
            self.texte(self.police, "Appuie sur ENTRÉE pour repartir", (300, 360))
        pygame.display.flip()  # Le Display Surface SDL présente la frame.

    def lancer(self):
        while self.actif:
            dt = min(self.horloge.tick(FPS) / 1000, 0.04)
            for event in pygame.event.get(): self.evenement(event)
            self.actualiser(dt)
            self.dessiner()
        pygame.quit()
        try:
            pygame.midi.quit()
        except (pygame.error, AttributeError):
            pass


if __name__ == "__main__":
    try:
        Jeu().lancer()
    except pygame.error as erreur:
        print("Impossible de démarrer Pygame :", erreur, file=sys.stderr)
        print("Vérifie que Pygame est installé et qu'un périphérique audio est disponible.", file=sys.stderr)
        raise SystemExit(1)

