import math
import numpy as np
import matplotlib.pyplot as plt
from tkinter import filedialog, messagebox
import os
import re
import tkinter as tk


"""
Algorithme pour traiter les G-CODES avec des commandes G0 et G1 très courtes
(segments de quelques 1/10 de mm)
Permet de modéliser les segment par des droites et des arcs de cercles
pour réduire le nombre de commande.
Uniquement pour gcode en 2D (plan XY)
"""

# =========================
# 0. main
# =========================

def parametres_standard() :
    #Tolérance pour l'algorithme de Newton
    #tol=1e-9
    #Nombre maximum d'itérations
    #maxiter=50,
    #Erreur maximum autorisée (mm) entre un point de la courbe et le cercle modélisé
    #err_thresh=0.01,
    #Distance maximum autorisée (mm) entre un point et la point cordée formée par le 1er point de la courbe et le dernier point.
    #Permet de définir si un alignement de point est considéré comme une ligne ou non.
    #dev_thresh_abs=0.01
    #Même paramètre que précédemment multiplié par la longueur de corde
    #dev_thresh_rel=0.0001
    #Angle minimum aurotisé pour les cercles modélisés
    #angle_min_deg=0.001
    #Rayon maximum autorisé pour le cercle modélisé
    #R_max_factor = 10e4


    tol=1e-9
    maxiter=50
    err_thresh=0.01
    dev_thresh_abs=0.01
    dev_thresh_rel=0.0001
    angle_min_deg=0.001
    R_max_factor=10e4

    dictio_param = {}
    dictio_param['tol'] = tol
    dictio_param['maxiter'] = maxiter
    dictio_param['err_thresh'] = err_thresh
    dictio_param['dev_thresh_abs'] = dev_thresh_abs
    dictio_param['dev_thresh_rel'] = dev_thresh_rel
    dictio_param['angle_min_deg'] = angle_min_deg
    dictio_param['R_max_factor'] = R_max_factor
    return dictio_param

def main(param_standard=False,path = None, path_output = None):
    """
    Fonction de modélisation de commandes G1 à faible pas
    par des G1, G2, G3 à pas plus grands.
    pts_comb0 = tableau des coordonnées X,Y [[x1,y1],[x2,y2],...]
    """

    if path == None :
        path, param_standard = selection_gcode()
    
    if path_output == None :
        path_output = modify_filename(path, suffix="_simplifie")

    if param_standard :
        dictio_param = parametres_standard()       
    else :
        dictio_param = saisir_parametres()


    tol = dictio_param['tol']
    maxiter = int(dictio_param['maxiter'])
    err_thresh = dictio_param['err_thresh']
    dev_thresh_abs = dictio_param['dev_thresh_abs']
    dev_thresh_rel = dictio_param['dev_thresh_rel']
    angle_min_deg = dictio_param['angle_min_deg']
    R_max_factor = dictio_param['R_max_factor']







    X_ligne = Y_ligne = Z_ligne = I_ligne = J_ligne = None
    X_ligne_old = Y_ligne_old = Z_ligne_old = I_ligne_old = J_ligne_old = None
    S_ligne = F_ligne = None
    S_ligne_old = F_ligne_old = None
    bloc_G = False
    bloc_G_old = False
    points = []


    def write_lines_circles_out(points) :
        # Écriture des arcs/segments simplifiés

        if len(points) >= 2:
            arcs = approx_curve_with_circles(
                np.asarray(points),
                err_thresh=err_thresh,
                tol=tol,
                maxiter=maxiter,
                dev_thresh_abs=dev_thresh_abs,
                dev_thresh_rel=dev_thresh_rel,
                angle_min_deg=angle_min_deg,
                R_max_factor=R_max_factor
            )
            x2_r = None
            y2_r = None
            x2_r_old = None
            y2_r_old = None
            arc_occurs = False
            first_arc = True
            
            for arc in arcs:
                if first_arc :
                    x1, y1 = arc['x1'], arc['y1']
                    x1_r = np.round(x1,3)
                    y1_r = np.round(y1,3)
                    fichier_output.write(f"G0 X{x1_r} Y{y1_r}\n")
                    first_arc = False
                if arc['type'] == 'line':
                    if arc_occurs == False :
                        fichier_output.write(f"G1 ")
                    arc_occurs = True
                    if x2_r is not None :
                        x2_r_old = x2_r
                    if y2_r is not None :
                        y2_r_old = y2_r
                    x2, y2 = arc['x2'], arc['y2']
                    x2_r = np.round(x2, 3)
                    y2_r = np.round(y2, 3)
                    if x2_r_old != x2_r and y2_r_old != y2_r :
                        fichier_output.write(f"X{x2_r} Y{y2_r}\n")
                    elif x2_r_old != x2_r :
                        fichier_output.write(f"X{x2_r}\n")
                    else :
                        fichier_output.write(f"Y{y2_r}\n")
                else:  # arc circulaire
                    arc_occurs = False
                    x1, y1 = arc['x1'], arc['y1']
                    x2, y2 = arc['x2'], arc['y2']
                    cx, cy = arc['cx'] - x1, arc['cy'] - y1
                    sens = arc['sens']  # G2 ou G3
                    x2_r = np.round(x2, 3)
                    y2_r = np.round(y2, 3)
                    cx_r = np.round(cx, 3)
                    cy_r = np.round(cy, 3)
                    fichier_output.write(f"{sens} X{x2_r} Y{y2_r} I{cx_r} J{cy_r}\n")
                    


        else:
            # Trop peu de points → recopier brut
            for p in points:
                fichier_output.write(f"G1 X{p[0]} Y{p[1]}\n")


    with open(path, 'r') as fichier, open(path_output, 'w') as fichier_output:
        k = 0
        for ligne in fichier:
            k+=1
            
            # --- Détection du type de bloc
            bloc_G_old = bloc_G
            if "G1" in ligne:
                bloc_G = True
            elif "G" in ligne:
                bloc_G = False

            #print(ligne[:-2], bloc_G)

            if X_ligne is not None :                
                X_ligne_old = X_ligne
            if Y_ligne is not None :
                Y_ligne_old = Y_ligne
            if Z_ligne is not None :
                Z_ligne_old = Z_ligne
            if I_ligne is not None :
                I_ligne_old = I_ligne
            if J_ligne is not None :
                J_ligne_old = J_ligne
            if S_ligne is not None :
                S_ligne_old = S_ligne
            if F_ligne is not None :
                F_ligne_old = F_ligne

            coord = coordonnees_ligne(ligne)
            X_ligne = coord.get("X", None)
            Y_ligne = coord.get("Y", None)
            Z_ligne = coord.get("Z", None)
            I_ligne = coord.get("I", None)
            J_ligne = coord.get("J", None)
            S_ligne = coord.get("S", None)
            F_ligne = coord.get("F", None)

            #print(X_ligne,Y_ligne,X_ligne_old,Y_ligne_old)


            #On écrit dans le fichier si on croise un F ou un S
            if bloc_G and (F_ligne is not None or S_ligne is not None) :
                write_lines_circles_out(points)
                if F_ligne is not None :
                    fichier_output.write(f"F{str(int(F_ligne))}\n")
                if S_ligne is not None :
                    fichier_output.write(f"S{str(int(S_ligne))}\n")
                #print("écriture")
                
                
                if X_ligne is not None and Y_ligne is not None :
                    points = [[X_ligne, Y_ligne]]
                elif X_ligne is not None :
                    points = [[X_ligne, Y_ligne_old]]
                elif Y_ligne is not None :
                    points = [[X_ligne_old, Y_ligne]]
                else :
                    points = []


            #On enregistre les points dans le bloc G
            elif bloc_G :
                if X_ligne is not None and Y_ligne is not None :
                    points.append([X_ligne, Y_ligne])
                elif X_ligne is not None :
                    points.append([X_ligne, Y_ligne_old])
                elif Y_ligne is not None :
                    points.append([X_ligne_old, Y_ligne])


            #Si on sort d'un bloc G1
            elif not bloc_G and bloc_G_old :
                write_lines_circles_out(points)
                points = []  # reset
                fichier_output.write(ligne)

            # --- Si pas dans un G1 → recopier la ligne telle quelle
            elif not bloc_G:
                fichier_output.write(ligne)


        # --- ⚠️ En sortie de boucle : traiter dernier bloc G1
        if bloc_G and len(points) >= 2:
            write_lines_circles_out(points)
            points = []
            

def coordonnees_ligne(ligne):
    # Cherche les valeurs de X, Y et Z dans la ligne
    coord_x = re.search(r'X(-?\d+(\.\d+)?)', ligne)
    coord_y = re.search(r'Y(-?\d+(\.\d+)?)', ligne)
    coord_z = re.search(r'Z(-?\d+(\.\d+)?)', ligne)
    coord_i = re.search(r'I(-?\d+(\.\d+)?)', ligne)
    coord_j = re.search(r'J(-?\d+(\.\d+)?)', ligne)
    coord_s = re.search(r'S(-?\d+(\.\d+)?)', ligne)
    coord_f = re.search(r'F(-?\d+(\.\d+)?)', ligne)
    
    # Crée le dictionnaire avec les valeurs trouvées
    coordonnees = {}
    if coord_x:
        coordonnees['X'] = float(coord_x.group(1))
    if coord_y:
        coordonnees['Y'] = float(coord_y.group(1))
    if coord_z:
        coordonnees['Z'] = float(coord_z.group(1))
    if coord_i:
        coordonnees['I'] = float(coord_i.group(1))
    if coord_j:
        coordonnees['J'] = float(coord_j.group(1))
    if coord_s:
        coordonnees['S'] = float(coord_s.group(1))
    if coord_f:
        coordonnees['F'] = float(coord_f.group(1))
    
    return coordonnees




# =========================
# 1. Ajustement d’un cercle
# =========================

def circle_radius_three_points(p0, pn, P):
    """
    Calcule le rayon du cercle passant par p0, pn et chaque point de P (intermédiaires).
    Retourne : (N,) tableau de rayons (np.inf si colinéaires)
    """
    p0 = np.asarray(p0, float)
    pn = np.asarray(pn, float)
    P  = np.asarray(P, float)

    # longueurs des côtés
    a = np.linalg.norm(P - pn, axis=1)   # |Pi - Pn|
    b = np.linalg.norm(P - p0, axis=1)   # |Pi - P0|
    c = np.linalg.norm(pn - p0)          # |Pn - P0|, scalaire

    num = a * b * c

    # aire du triangle via produit vectoriel 2D
    v1 = P - p0
    v2 = pn - p0
    cross = v1[:,0]*v2[1] - v1[:,1]*v2[0]
    area = np.abs(cross) / 2.0

    denom = 4.0 * area

    R = np.empty_like(num, dtype=float)
    np.divide(num, denom, out=R, where=denom > 1e-12)
    R[denom <= 1e-12] = np.inf

    return R

def signe_init_t_from_curvature(points):
    #Donne le signe du point de départ pour le calcul par newton
    #Soit +1 soit -1, selon la courbure de la courbe à modéslise par un cercle
    p0 = points[0]
    pn = points[-1]
    pm = points[len(points)//2]  # point intermédiaire
    d = pn - p0
    v = pm - p0
    cross = d[0]*v[1] - d[1]*v[0]
    dlen = np.linalg.norm(d)
    if cross > 0:
        return -1   # centre du bon côté
    else:
        return +1


def best_circle_through_ends_v2(points, tol=1e-9, maxiter=50,
                                dev_thresh_abs=0.1, dev_thresh_rel=0.1,
                                angle_min_deg=1.0, R_max_factor=1e4,
                                verbose=False):
    """
    Retourne : (cx, cy, R, t, is_line, reason)
    - if is_line True -> the segment should be treated as a straight line (no useful circle)
    - reason is a short string explaining why it was treated as a line

    1. points

    Type : liste ou array [(x1, y1), (x2, y2), ...]

    Rôle : série de points 2D à approximer par un cercle (ou une droite).

    Contraintes : au moins 3 points pour que l’approximation ait un sens.

    2. tol

    Type : float (ex. 1e-9)

    Rôle : tolérance de convergence de l’algorithme de Newton.

    Si F(t) devient inférieur à tol, on considère la solution trouvée.

    Plus petit = plus précis, mais peut ralentir ou poser des problèmes numériques.

    3. maxiter

    Type : int (ex. 50)

    Rôle : nombre maximum d’itérations pour Newton.

    Utilité : éviter des boucles infinies si la convergence est difficile.

    4. dev_thresh_abs

    Type : float (ex. 1e-3, soit 0.001 mm)

    Rôle : seuil absolu de déviation par rapport à la corde reliant les points de début et de fin.

    Si tous les points sont à moins de dev_thresh_abs de cette corde → on considère la séquence comme colinéaire et on renvoie "ligne".

    5. dev_thresh_rel

    Type : float (ex. 1e-3)

    Rôle : seuil relatif à la longueur de la corde (longueur * dev_thresh_rel).

    Utile si tes coordonnées sont dans des échelles variables :

    Pour une grande pièce, une déviation de 0.1 mm peut être négligeable.

    Pour une petite pièce, elle est importante.

    La fonction prend le max entre dev_thresh_abs et dev_thresh_rel * dlen.

    6. angle_min_deg

    Type : float (ex. 1.0 degré)

    Rôle : angle minimum (en degrés) de l’arc de cercle trouvé.

    Si l’arc est trop "plat" (< angle_min_deg), on considère que c’est inutile d’utiliser un arc et on renvoie une ligne.

    7. R_max_factor

    Type : float (ex. 1e3)

    Rôle : facteur maximum entre le rayon du cercle trouvé et la longueur de la corde.

    Exemple : si la corde fait 10 mm, et que le rayon trouvé dépasse 10 * 1000 = 10 000 mm, le cercle est trop grand → l’arc est quasi-plat → on le traite comme une ligne.

    8. verbose

    Type : bool (False par défaut)

    Rôle : si True, affiche les détails de l’itération Newton (valeurs de t, F(t), etc.) et les seuils de vérification.

    Utile pour debugger ou comprendre pourquoi une séquence est traitée comme ligne ou cercle.
    
    """
    P = np.asarray(points, dtype=float)
    if P.shape[0] < 3:
        raise ValueError("Il faut au moins 3 points pour approximer un arc.")
    p0 = P[0]; pn = P[-1]
    d = pn - p0
    dlen = np.linalg.norm(d)
    if dlen == 0:
        return None, None, float('inf'), t, True, "first and last points identical"
    # distance des points à la corde (ligne p0-pn)
    # cross product magnitude / dlen
    vecs = P - p0
    cross = d[0]*vecs[:,1] - d[1]*vecs[:,0]
    dists_to_chord = np.abs(cross) / dlen
    max_dev = np.max(dists_to_chord)
    # Seuil combiné (absolu ou relatif à la longueur du segment)
    dev_thresh = max(dev_thresh_abs, dev_thresh_rel * dlen)
    if verbose:
        print(f"dlen={dlen:.6g}, max_dev={max_dev:.6g}, dev_thresh={dev_thresh:.6g}")
    if max_dev <= dev_thresh:
        return None, None, float('inf'), 0.0, True, "points_colinear"

    # préparation pour Newton
    mid = (p0 + pn)/2.0
    perp = np.array([-d[1], d[0]]) / dlen
    alphas = np.dot(mid - P, perp)

    def F(t):
        c = mid + t*perp
        fi = np.linalg.norm(P - c, axis=1)
        R = math.hypot(dlen/2.0, t)
        fi_safe = np.where(fi == 0, 1e-12, fi)
        term = (fi - R) * ((alphas + t) / fi_safe - t / R)
        return term.sum()

    def Fprime_num(t):
        h = 1e-6 + abs(t)*1e-8
        return (F(t+h) - F(t-h)) / (2*h)


    # Newton iterations
    
    # ======================
    # Initialisation de t
    # ======================

    #Idée : t représente la position du point sur la médiatrice entre le point de départ (p0) et le point d'arrivée (pn)
    #En prenant les points un par un, on cherche le rayon du cercle qui passe par p0,pn et le point intermédiaire
    #On déduit les rayons, et on sait que le rayon recherché se trouve entre le min et le max.
    #On initalise donc t selon la moyenne de ces rayons.

    if P.shape[0] > 2:
        R_all = circle_radius_three_points(p0, pn, P[1:-1])
        R_all = R_all[np.isfinite(R_all)]
        if len(R_all) > 0:
            R_min, R_max = np.min(R_all), np.max(R_all)
            #R_init = 0.5*(R_min + R_max)
            #On test R_min, fonctionne mieux
            R_init = R_min
            # conversion R -> t
            try:
                t_abs = math.sqrt(R_init**2 - (dlen/2.0)**2)
            except ValueError:
                t_abs = dlen  # fallback si pb numérique
            
            
        else:
            t = dlen  # fallback
    else:
        t = dlen  # fallback si seulement 2 pts (ne devrait pas arriver ici)

    #On met t avec le bon signe selon la coubure de la courbe, pour commencer du bon côté
    sign = signe_init_t_from_curvature(points)
    t = sign * t_abs

    #t = dlen * sign

    #t = max_dev if max_dev > 0 else dlen/10.0
    fval = F(t)
    for k in range(maxiter):
        fp = Fprime_num(t)
        if abs(fp) < 1e-16:
            if verbose:
                print("Derivative too small, stop.")
            break
        step = - fval / fp
        # safeguard
        max_step = max(1.0, abs(t)*2.0, dlen*2.0)
        if abs(step) > max_step:
            step = math.copysign(max_step, step)
        t += step
        fval = F(t)
        if verbose:
            print(f"iter {k}: t={t:.6g}, F={fval:.6g}, step={step:.6g}")
        if abs(fval) < tol:
            break

    center = mid + t*perp
    radius = math.hypot(dlen/2.0, t)

    # Vérifications post-solution
    if radius > R_max_factor * dlen:
        return None, None, float('inf'), t, True, "radius_too_large"
    # angle central
    val = dlen / (2.0 * radius)
    val = max(-1.0, min(1.0, val))
    angle = 2.0 * math.asin(val)  # radians
    if angle < math.radians(angle_min_deg):
        return None, None, float('inf'), t, True, "angle_too_small"

    # tout ok -> retourner le cercle
    return float(center[0]), float(center[1]), float(radius), float(t), False, "ok"

# ================================
# 2. Erreur d’un arc de cercle
# ================================
def arc_error(points, cx, cy, R):
    """Erreur max entre points et cercle donné."""
    if np.isinf(R):  # cas ligne
        return 0.0
    d = np.sqrt((points[:,0]-cx)**2 + (points[:,1]-cy)**2)
    return np.max(np.abs(d - R))



# ==========================================
# 3. Approximation par plusieurs arcs
# ==========================================
def approx_curve_with_circles(points, err_thresh=0.1, **kwargs):
    
    """
    Approxime une courbe par plusieurs arcs de cercles OU lignes droites.

    Args:
        points : liste/array Nx2
        err_thresh : seuil d’erreur max autorisée
        **kwargs : paramètres transmis à best_circle_through_ends_v2

    Returns:
        arcs : liste de dicts 
               - si cercle : {"type":"arc","cx":..,"cy":..,"R":..,"i0":..,"i1":..}
               - si ligne  : {"type":"line","x1":..,"y1":..,"x2":..,"y2":..,"i0":..,"i1":..}
    """
    arcs = []
    N = len(points)
    i0 = 0
    i1 = i0+3  # au moins 3 points

    k = 0
    while i0 < N-2:
        k+=1
        if k>10*N :
            stop

        subpts = points[i0:i1]
        x1,y1 = subpts[0]
        x2,y2 = subpts[-1]
        
        cx, cy, R, t, is_line, reason = best_circle_through_ends_v2(subpts, **kwargs)

        if is_line :
            #Si on est au dernier point
            if i1 >= N:
                # dernier point -> ligne forcée
                arcs.append({
                    "type": "line", "x1": x1, "y1": y1,
                    "x2": x2, "y2": y2,
                    "i0": i0, "i1": i1
                })
                #On sort de la boucle
                i0 = N-2
                return arcs
            # on tente d'ajouter un point
            else :
                i1 += 1

        else :
            err = arc_error(subpts, cx, cy, R)
            #Angle formé par le cercle, on s'arrête à 180°
            x1,y1 = subpts[0]
            x2,y2 = subpts[-1]
            xm, ym = points[(i0+i1)//2]
            sens = arc_direction_with_mid(cx, cy, x1, y1,x2, y2, xm, ym)
            angle_occurs = arc_angle(subpts, (cx, cy),sens)

            if err > err_thresh or i1 >= N or angle_occurs > (np.pi*1.1) or reason == "first and last points identical" :

                #Cas où on a 3 points seulement
                if i1 - i0 <= 3 :
                    i1 = i0 + 2
                    subpts = points[i0:i1]
                    x1,y1 = subpts[0]
                    x2,y2 = subpts[-1]
                    arcs.append({
                        "type": "line", "x1": x1, "y1": y1,
                        "x2": x2, "y2": y2,
                        "i0": i0, "i1": i1
                    })

                else :
                    
                    # erreur trop grande, on revient au point précédent
                    if err > err_thresh or reason == "first and last points identical" :
                        i1 -= 1
                    subpts = points[i0:i1]
                    x1,y1 = subpts[0]
                    x2,y2 = subpts[-1]
                    cx, cy, R, t, is_line, reason = best_circle_through_ends_v2(subpts, **kwargs)
                    if is_line :
                        arcs.append({
                            "type": "line", "x1": x1, "y1": y1,
                            "x2": x2, "y2": y2,
                            "i0": i0, "i1": i1
                        })
                    else :
                        x1,y1 = subpts[0]
                        x2,y2 = subpts[-1]
                        xm = points[(i0+i1)//2][0]
                        ym = points[(i0+i1)//2][1]
                        sens = arc_direction_with_mid(cx, cy, x1, y1, x2, y2, xm, ym)
                        arcs.append({
                            "type": "arc", "cx": cx, "cy": cy, "R": R,
                            "x1":x1,"y1":y1,
                            "x2":x2,"y2":y2,
                            "i0": i0, "i1": i1,
                            "sens":sens
                        })
                i0 = i1-1
                i1 = i0+3  # au moins 3 points
            else :
                i1 +=1
    # s’il reste 2 points non traités -> ligne finale
    if i0 < N-1:
        arcs.append({
            "type": "line",
            "x1": points[i0,0], "y1": points[i0,1],
            "x2": points[N-1,0], "y2": points[N-1,1],
            "i0": i0, "i1": N-1
        })

    # Raccorder les arcs identiques
    # Tolérance de raccordement à 5/100 mm
    tolerance_raccor = 0.05

    arcs_new = []
    current_arc = None

    for arc in arcs:
        if arc["type"] == "arc":
            if current_arc is None:
                # Premier arc en cours
                current_arc = arc.copy()
            else:
                # Comparaison avec l'arc courant
                dcx = abs(current_arc["cx"] - arc["cx"])
                dcy = abs(current_arc["cy"] - arc["cy"])
                dR  = abs(current_arc["R"]  - arc["R"])
                same_sens = current_arc["sens"] == arc["sens"]

                if dcx < tolerance_raccor and dcy < tolerance_raccor and dR < tolerance_raccor and same_sens:
                    # Fusion : on garde début de current_arc et fin du nouvel arc
                    current_arc["x2"] = arc["x2"]
                    current_arc["y2"] = arc["y2"]
                    current_arc["i1"] = arc["i1"]
                    # (cx,cy,R,sens restent les mêmes)
                else:
                    # On termine l'arc courant et on redémarre
                    arcs_new.append(current_arc)
                    current_arc = arc.copy()
        else:
            # Si on rencontre une ligne ou autre → on clôture l'arc courant
            if current_arc is not None:
                arcs_new.append(current_arc)
                current_arc = None
            arcs_new.append(arc)

    # Ajouter le dernier arc en cours
    if current_arc is not None:
        arcs_new.append(current_arc)

    arcs = arcs_new



    return arcs

def normalize_angle(angle):
    """Ramène un angle dans l’intervalle [-pi, pi]."""
    return (angle + np.pi) % (2*np.pi) - np.pi

def arc_angle(points, center, sens):
    cx, cy = center
    points = np.asarray(points, dtype=float)

    # angles polaires
    angle_dep = np.arctan2(points[0][1] - cy, points[0][0] - cx)
    angle_arr = np.arctan2(points[-1][1] - cy, points[-1][0] - cx)

    # différence normalisée dans [-pi, pi]
    angle_total = normalize_angle(angle_arr - angle_dep)

    if sens == "G2":  # Horaire
        if angle_total > 0:
            angle_total -= 2*np.pi
    elif sens == "G3":  # Anti-horaire
        if angle_total < 0:
            angle_total += 2*np.pi

    return abs(angle_total)

def arc_direction_with_mid(cx, cy, x0, y0, x1, y1, xm, ym):
    """
    Détermine si l’arc passe par (xm, ym) dans le sens G2 (horaire) ou G3 (anti-horaire).
    """
    # Vecteurs depuis le centre
    v0 = np.array([x0 - cx, y0 - cy])
    v1 = np.array([x1 - cx, y1 - cy])
    vm = np.array([xm - cx, ym - cy])

    # Angles polaires
    a0 = np.arctan2(v0[1], v0[0])
    a1 = np.arctan2(v1[1], v1[0])
    am = np.arctan2(vm[1], vm[0])

    # Normalisation dans [-pi, pi]
    def norm(a): return (a + 2*np.pi) % (2*np.pi)
    a0, a1, am = map(norm, (a0, a1, am))

    # Différences d'angles
    d01 = (a1 - a0) % (2*np.pi)   # angle de a0 → a1 en CCW
    d0m = (am - a0) % (2*np.pi)   # angle de a0 → am en CCW

    # Si le milieu est inclus dans le balayage CCW de 0→1, alors sens = G3
    if d0m < d01:
        return "G3"   # anti-horaire
    else:
        return "G2"   # horaire


            

# ==========================
# 5. Interface utilsiateur
# ==========================
            


try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    DND_AVAILABLE = True
    TkRootClass = TkinterDnD.Tk
except ImportError:
    DND_AVAILABLE = False
    TkRootClass = tk.Tk


def selection_gcode():
    """
    Ouvre une fenêtre permettant de sélectionner un fichier G-code
    (par navigation ou drag & drop).
    Permet aussi de choisir entre paramètres standards et personnalisés.
    Retourne [path, param_standard] avec :
        path : str -> chemin du fichier G-code
        param_standard : bool -> True si standard, False si personnalisé
    """

    result = []

    def browse_file():
        filetypes = [("G-code files", "*.nc *.txt *.gcode"),
                     ("All files", "*.*")]
        filename = filedialog.askopenfilename(title="Sélectionner un fichier G-code",
                                              filetypes=filetypes)
        if filename:
            entry_file.delete(0, tk.END)
            entry_file.insert(0, filename)
            update_valider_state()

    def drop_file(event):
        try:
            files = root.tk.splitlist(event.data)
        except Exception:
            files = [event.data.strip("{}")]
        if not files:
            return
        filepath = files[0]
        if filepath.lower().endswith((".nc", ".txt", ".gcode")):
            entry_file.delete(0, tk.END)
            entry_file.insert(0, filepath)
            update_valider_state()
        else:
            messagebox.showerror("Erreur", "Format non supporté !\nFormats acceptés : .nc, .txt, .gcode")

    def update_valider_state(event=None):
        if entry_file.get().strip():
            btn_valider.config(state="normal")
        else:
            btn_valider.config(state="disabled")

    def choisir_standard():
        var_custom.set(0)

    def choisir_custom():
        var_standard.set(0)

    def valider():
        path = entry_file.get().strip()
        if not path:
            messagebox.showerror("Erreur", "Aucun fichier G-code sélectionné.")
            return
        param_standard = bool(var_standard.get())
        result.extend([path, param_standard])
        root.destroy()

    # --- Fenêtre principale
    root = TkRootClass()
    root.title("Sélection G-code")
    root.geometry("600x250")

    # Texte explicatif
    text = "Algorithme permettant de traiter un G-code pour préparer l'usinage\n"
    text += "Glisser le fichier G-code ci-dessous ou sélectionner le chemin : "
    label_text = tk.Label(root, text=text,
                          font=("Arial", 12), anchor="w", justify="left")
    label_text.pack(pady=10, padx=10, fill="x")

    # Sélection du fichier
    frame_file = tk.Frame(root)
    frame_file.pack(pady=10, fill="x", padx=10)

    tk.Label(frame_file, text="Fichier G-code :", font=("Arial", 10)).grid(row=0, column=0, sticky="w")
    entry_file = tk.Entry(frame_file, width=50)
    entry_file.grid(row=0, column=1, padx=5)
    btn_browse = tk.Button(frame_file, text="Browse", command=browse_file)
    btn_browse.grid(row=0, column=2, padx=5)

    # Drag & Drop (si dispo)
    if DND_AVAILABLE:
        entry_file.drop_target_register(DND_FILES)
        entry_file.dnd_bind("<<Drop>>", drop_file)

    # Choix paramètres
    frame_params = tk.Frame(root)
    frame_params.pack(pady=15)

    var_standard = tk.IntVar(value=1)
    var_custom = tk.IntVar(value=0)

    check_standard = tk.Checkbutton(frame_params, text="Paramètres standards",
                                    variable=var_standard, command=choisir_standard)
    check_standard.grid(row=0, column=0, padx=20, sticky="w")

    check_custom = tk.Checkbutton(frame_params, text="Paramètres personnalisés",
                                  variable=var_custom, command=choisir_custom)
    check_custom.grid(row=0, column=1, padx=20, sticky="w")

    # Bouton Valider
    btn_valider = tk.Button(root, text="Valider", state="disabled", command=valider)
    btn_valider.pack(pady=15)

    root.mainloop()
    return result



def modify_filename(path, suffix="", new_ext=None):
    """
    Modifie le nom du fichier (avant extension) en ajoutant un suffixe
    et éventuellement change l'extension.

    Arguments :
        path (str)     : chemin complet du fichier
        suffix (str)   : texte à ajouter avant l'extension (ex: "_mod")
        new_ext (str)  : nouvelle extension (ex: ".txt" ou "txt").
                         Si None, garde l'extension existante.

    Retourne :
        str : nouveau chemin du fichier
    """
    directory, filename = os.path.split(path)
    name, ext = os.path.splitext(filename)

    # Normaliser l’extension (ajouter le "." si absent)
    if new_ext is not None:
        if not new_ext.startswith("."):
            new_ext = "." + new_ext
    else:
        new_ext = ext

    new_filename = f"{name}{suffix}{new_ext}"
    return os.path.join(directory, new_filename)

def saisir_parametres():
    """
    Ouvre une fenêtre de saisie des paramètres et renvoie un dictionnaire.
    L'utilisateur ne peut valider que si tous les champs contiennent des valeurs positives.
    """

    dictio_param = parametres_standard()       

    tol_stand = dictio_param['tol']
    maxiter_stand = int(dictio_param['maxiter'])
    err_thresh_stand = dictio_param['err_thresh']
    dev_thresh_abs_stand = dictio_param['dev_thresh_abs']
    dev_thresh_rel_stand = dictio_param['dev_thresh_rel']
    angle_min_deg_stand = dictio_param['angle_min_deg']
    R_max_factor_stand = dictio_param['R_max_factor']

    # Définitions des paramètres avec descriptions et valeurs par défaut
    parametres = {
        "tol": ("Tolérance pour l'algorithme de Newton", tol_stand),
        "maxiter": ("Nombre maximum d'itérations", maxiter_stand),
        "err_thresh": ("Erreur maximum autorisée (mm) entre un point de la courbe et le cercle modélisé", err_thresh_stand),
        "dev_thresh_abs": ("Distance maximum (mm) entre un point et la corde (alignement)", dev_thresh_abs_stand),
        "dev_thresh_rel": ("Distance relative (multiplié par la longueur de corde)", dev_thresh_rel_stand),
        "angle_min_deg": ("Angle minimum autorisé pour les cercles modélisés (°)", angle_min_deg_stand),
        "R_max_factor": ("Rayon maximum autorisé pour le cercle modélisé", R_max_factor_stand),
    }

    result = {}

    # Callback de validation
    def validate():
        try:
            for key, (desc, default) in parametres.items():
                val_str = entries[key].get()
                if val_str.strip() == "":
                    raise ValueError(f"Champ vide : {desc}")
                val = float(val_str)
                if val <= 0:
                    raise ValueError(f"Valeur non positive pour : {desc}")
                result[key] = val
            root.quit()
            root.destroy()
        except ValueError as e:
            messagebox.showerror("Erreur de saisie", str(e))

    # --- Fenêtre principale ---
    root = tk.Tk()
    root.title("Saisie des paramètres")

    frame = tk.Frame(root)
    frame.pack(padx=10, pady=10)

    entries = {}
    for i, (key, (desc, default)) in enumerate(parametres.items()):
        tk.Label(frame, text=desc, anchor="w", justify="left").grid(row=i, column=0, sticky="w", pady=2)
        entry = tk.Entry(frame, width=20)
        entry.insert(0, str(default))
        entry.grid(row=i, column=1, padx=5, pady=2)
        entries[key] = entry

    # Bouton de validation
    validate_btn = tk.Button(root, text="Valider", command=validate)
    validate_btn.pack(pady=10)

    root.mainloop()

    return result



if __name__ == "__main__" :
    main()
