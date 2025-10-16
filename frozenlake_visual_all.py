# frozenlake_visual_all.py
# Visualizador BFS / DFS con visitados, frontera y nodo expandido
# Controles: [1..4] problema | B BFS | D DFS | → paso | SPACE auto | R reset | V números

import pygame as pg
from collections import deque
import sys, time

# -----------------------
# Config visual
# -----------------------
TILE    = 95
MARGIN  = 28
PANEL_H = 180
FPS     = 60
MODE_FLAGS = pg.SCALED

# Colores
BG        = (240,246,255)
ICE       = (200,230,255)   # libre
SAND      = (255,242,180)   # visitada
FRONTIER  = (177,214,235)   # frontera
WALL      = (35,38,48)
PATH_CLR  = (0,160,130)
START_CLR = (35,160,70)
GOAL_CLR  = (255,137,79)
EXPAND_BD = (255,140,0)
GRID_CLR  = (225,225,225)
TEXT      = (26,26,26)
TEXT_SOFT = (95,95,95)

pg.init()
# Fuentes más pequeñas para que quepa todo
FONT  = pg.font.SysFont("consolas,menlo,monospace", 18)
SMALL = pg.font.SysFont("consolas,menlo,monospace", 15)
BIG   = pg.font.SysFont("consolas,menlo,monospace", 20, bold=True)

# -----------------------
# Problemas (ajústalos si ocupas)
# -----------------------
PROBLEMAS = {
    "P1": {  # Robot 5x5
        "name": "Robot 5x5",
        "rows": 5, "cols": 5,
        "start": (1,1),
        "goals": {(5,5)},
        "mode": "one",
        "walls": {(2,3),(3,3),(3,4),(4,3)},
        "order": [(1,0),(0,1),(0,-1),(-1,0)]  # D,R,L,U
    },
    "P2": {  # Dron 5x7 (ejemplo)
        "name": "Dron 5x7",
        "rows": 5, "cols": 7,
        "start": (1,1),
        "goals": {(3,5)},
        "mode": "one",
        "walls": {(2,2),(3,4),(3,6),(3,7),(4,2),(4,4),(5,2)},
        "order": [(0,1),(1,0),(0,-1),(-1,0)]  # R,D,L,U
    },
    "P3": {  # Isla 5x7
        "name": "Isla 5x7",
        "rows": 5, "cols": 7,
        "start": (5,1),
        "goals": {(3,5)},
        "mode": "one",
        "walls": {(2,2),(3,4),(3,6),(3,7),(4,2),(4,4),(5,2)},
        "order": [(0,1),(1,0),(0,-1),(-1,0)]
    },
    "P4": {  # Repartidor 4x4 con 3 metas
        "name": "Repartidor 4x4 (3 metas)",
        "rows": 4, "cols": 4,
        "start": (1,1),
        "goals": {(1,2),(2,1),(3,3)},
        "mode": "all",
        "walls": {(2,2),(2,3),(3,2)},
        "order": [(0,1),(1,0),(0,-1),(-1,0)]
    },
}

# -----------------------
# Utilidades
# -----------------------
def in_bounds(r,c,R,C): return 1<=r<=R and 1<=c<=C

def neighbors(rc, prob):
    r,c = rc
    out = []
    for dr,dc in prob["order"]:
        nr,nc = r+dr,c+dc
        if in_bounds(nr,nc,prob["rows"],prob["cols"]) and (nr,nc) not in prob["walls"]:
            out.append((nr,nc))
    return out

def draw_grid(surf, prob, state, show_numbers=True):
    R,C = prob["rows"], prob["cols"]
    surf.fill(BG)

    # Celdas
    for rr in range(1,R+1):
        for cc in range(1,C+1):
            x = MARGIN+(cc-1)*TILE
            y = MARGIN+(rr-1)*TILE
            rect = pg.Rect(x,y,TILE,TILE)

            if (rr,cc) in prob["walls"]:
                col = WALL
            elif (rr,cc) in state["visited"]:
                col = SAND
            elif (rr,cc) in state["frontier"]:
                col = FRONTIER
            else:
                col = ICE
            pg.draw.rect(surf,col,rect)
            pg.draw.rect(surf,GRID_CLR,rect,1)

            if show_numbers:
                n = state["visit_order"].get((rr,cc))
                if n is not None:
                    tx = SMALL.render(str(n),True,TEXT_SOFT)
                    surf.blit(tx,(x+TILE-22,y+6))

    # Metas
    for (gr,gc) in prob["goals"]:
        gx = MARGIN+(gc-0.5)*TILE
        gy = MARGIN+(gr-0.5)*TILE
        pg.draw.circle(surf,GOAL_CLR,(int(gx),int(gy)),TILE//3)

    # Inicio
    sx = MARGIN+(prob["start"][1]-0.5)*TILE
    sy = MARGIN+(prob["start"][0]-0.5)*TILE
    pg.draw.circle(surf,START_CLR,(int(sx),int(sy)),TILE//3)

    # Nodo expandido
    if state["expanded"] is not None:
        er,ec = state["expanded"]
        ex = MARGIN+(ec-1)*TILE
        ey = MARGIN+(er-1)*TILE
        pg.draw.rect(surf,EXPAND_BD,pg.Rect(ex,ey,TILE,TILE),5)

    # Camino final (blindado si path es None)
    path = state.get("path") or []
    if len(path) >= 2:
        pts = []
        for (r,c) in path:
            cx = MARGIN+(c-0.5)*TILE
            cy = MARGIN+(r-0.5)*TILE
            pts.append((int(cx),int(cy)))
        pg.draw.lines(surf,PATH_CLR,False,pts,5)

def draw_panel(surf, prob_key, prob, state, algo, show_numbers):
    y0 = MARGIN + prob["rows"]*TILE + 12
    title = f"Problema: {prob['name']} ({prob_key})   Algoritmo: {algo}   Modo metas: {'Todas' if prob['mode']=='all' else 'Una'}"
    l2 = f"Paso: {state['step']}   Visitados: {len(state['visited'])}   Frontera: {len(state['frontier'])}   Metas: {len(prob['goals'])}"
    keys = "Teclas: [1..4] problema   [B] BFS   [D] DFS   [→] paso   [SPACE] auto   [R] reset   [V] #visitas"
    surf.blit(BIG.render(title,True,TEXT),(MARGIN,y0))
    surf.blit(FONT.render(l2,True,TEXT),(MARGIN,y0+28))
    surf.blit(SMALL.render(keys,True,TEXT_SOFT),(MARGIN,y0+56))

# -----------------------
# BFS / DFS → lista de frames
# -----------------------
def reconstruct_path(parents,last):
    path=[]; u=last
    while u in parents and parents[u] is not None:
        path.append(u); u=parents[u]
    path.append(u); path.reverse()
    # si son estados multi-meta, vienen como ((r,c),done)
    return [u[0] if isinstance(u,tuple) and isinstance(u[0],tuple) else u for u in path]

def bfs(prob):
    frames=[]
    multi = prob["mode"]=="all"
    start = prob["start"]
    start_state = (start,frozenset()) if multi else start

    q=deque([start_state])
    parents={start_state:None}
    visited={start_state}
    visit_order={ start if not multi else start_state[0]: 1 }
    step=1

    while q:
        cur=q.popleft()
        cur_pos = cur[0] if multi else cur

        frontier_cells=[(s[0] if multi else s) for s in list(q)]
        frames.append(dict(step=step,visited=set(visit_order.keys()),
                           frontier=frontier_cells,visit_order=visit_order.copy(),
                           expanded=cur_pos,path=[]))
        step+=1

        # check metas
        if not multi and cur_pos in prob["goals"]:
            frames[-1]["path"]=reconstruct_path(parents,cur)
            return frames
        if multi:
            pos,done=cur
            done=set(done)
            if pos in prob["goals"]: done.add(pos)
            if len(done)==len(prob["goals"]):
                frames[-1]["path"]=reconstruct_path(parents,cur)
                return frames

        # expand
        for nb in neighbors(cur_pos,prob):
            nxt=(nb,frozenset(done|({nb} if nb in prob["goals"] else set()))) if multi else nb
            if nxt not in visited:
                visited.add(nxt); parents[nxt]=cur; q.append(nxt)
                vp = nb if not multi else nxt[0]
                if vp not in visit_order:
                    visit_order[vp]=len(visit_order)+1

    return frames

def dfs(prob):
    frames=[]
    multi = prob["mode"]=="all"
    start = prob["start"]
    start_state = (start,frozenset()) if multi else start

    stack=[start_state]
    parents={start_state:None}
    visited={start_state}
    visit_order={ start if not multi else start_state[0]: 1 }
    step=1

    while stack:
        cur=stack.pop()
        cur_pos = cur[0] if multi else cur

        frontier_cells=[(s[0] if multi else s) for s in stack]
        frames.append(dict(step=step,visited=set(visit_order.keys()),
                           frontier=frontier_cells,visit_order=visit_order.copy(),
                           expanded=cur_pos,path=[]))
        step+=1

        if not multi and cur_pos in prob["goals"]:
            frames[-1]["path"]=reconstruct_path(parents,cur)
            return frames
        if multi:
            pos,done=cur
            done=set(done)
            if pos in prob["goals"]: done.add(pos)
            if len(done)==len(prob["goals"]):
                frames[-1]["path"]=reconstruct_path(parents,cur)
                return frames

        # expand (para DFS empujamos en orden inverso)
        for nb in reversed(neighbors(cur_pos,prob)):
            nxt=(nb,frozenset(done|({nb} if nb in prob["goals"] else set()))) if multi else nb
            if nxt not in visited:
                visited.add(nxt); parents[nxt]=cur; stack.append(nxt)
                vp = nb if not multi else nxt[0]
                if vp not in visit_order:
                    visit_order[vp]=len(visit_order)+1

    return frames

# -----------------------
# Main
# -----------------------
def main():
    current="P1"; algo="DFS"
    frames=[]; idx=0; auto=False; show_nums=True

    def recompute():
        nonlocal frames,idx
        prob=PROBLEMAS[current]
        frames = bfs(prob) if algo=="BFS" else dfs(prob)
        idx=0

    prob=PROBLEMAS[current]; recompute()

    screen_w = MARGIN*2 + prob["cols"]*TILE
    screen_h = MARGIN*2 + prob["rows"]*TILE + PANEL_H
    screen   = pg.display.set_mode((screen_w,screen_h), MODE_FLAGS)
    pg.display.set_caption("Búsqueda por Profundidad y Anchura — Visual")
    clock=pg.time.Clock()

    while True:
        for e in pg.event.get():
            if e.type==pg.QUIT:
                pg.quit(); sys.exit()
            if e.type==pg.KEYDOWN:
                if e.key in (pg.K_1,pg.K_2,pg.K_3,pg.K_4):
                    current=f"P{e.key-pg.K_0}"; prob=PROBLEMAS[current]
                    recompute()
                    screen_w = MARGIN*2 + prob["cols"]*TILE
                    screen_h = MARGIN*2 + prob["rows"]*TILE + PANEL_H
                    screen   = pg.display.set_mode((screen_w,screen_h), MODE_FLAGS)
                elif e.key==pg.K_b: algo="BFS"; recompute()
                elif e.key==pg.K_d: algo="DFS"; recompute()
                elif e.key==pg.K_RIGHT: idx=min(idx+1, max(0,len(frames)-1))
                elif e.key==pg.K_SPACE: auto=not auto
                elif e.key==pg.K_r: recompute()
                elif e.key==pg.K_v: show_nums=not show_nums

        if auto and idx < max(0,len(frames)-1):
            idx += 1; time.sleep(0.08)

        fr = frames[idx] if frames else dict(step=0,visited=set(),frontier=[],visit_order={},expanded=None,path=[])
        state=dict(step=fr["step"],visited=fr["visited"],frontier=fr["frontier"],
                   visit_order=fr["visit_order"],expanded=fr["expanded"],
                   path=(fr.get("path") or []))  # <- blindado

        screen.fill(BG)
        draw_grid(screen, prob, state, show_numbers=show_nums)
        draw_panel(screen, current, prob, state, algo, show_nums)
        pg.display.flip()
        clock.tick(FPS)

if __name__=="__main__":
    main()

