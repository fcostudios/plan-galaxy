#!/usr/bin/env python3
"""
plan-galaxy — Universo de Proyectos
Genera una visualización 3D "galaxia" (HTML autocontenido) a partir de uno o
más archivos de cronograma. Cada archivo se convierte en una galaxia; los
capítulos del plan en sistemas estelares; las tareas hoja en planetas cuyo
tipo de mundo (volcánico → habitable) revela su estado.

Formatos soportados (vía MPXJ UniversalProjectReader): MS Project .mpp,
MSPDI .xml, .mpx, Primavera P6 .xer/.pmxml, Asta, GanttProject, y más.

Prueba sin instalar nada más:      plan-galaxy --demo --open
Con tu plan real (requiere Java):  plan-galaxy plan.mpp --open
"""
import argparse
import datetime as dt
import html
import json
import re
import sys
import webbrowser
from importlib import resources
from pathlib import Path

MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun',
         'jul', 'ago', 'sep', 'oct', 'nov', 'dic']
HUES = [0x3987e5, 0xd55181, 0x9085e9, 0xd95926,
        0x1baf7a, 0xeda100, 0xe87ba4, 0x4a9ad6]
MARKER = '/*__PLAN__*/null/*__ENDPLAN__*/'


# ───────────────────────── utilidades ─────────────────────────

def fmt(d):
    return f"{d.day} {MESES[d.month - 1]} {str(d.year)[2:]}" if d else '—'


def clean(s):
    return re.sub(r'\s+', ' ', str(s)).strip() if s is not None else ''


def d2date(ldt):
    return dt.date(ldt.getYear(), ldt.getMonthValue(), ldt.getDayOfMonth()) if ldt else None


def leaves(t):
    ch = list(t.getChildTasks())
    if not ch:
        return [t]
    out = []
    for c in ch:
        out.extend(leaves(c))
    return out


def semaforo(pct, start, fin, today, grace_days):
    """Estado real-vs-esperado de una tarea. Devuelve (status, expected)."""
    if pct >= 100:
        return 'done', 100
    if start and start > today:
        return 'pending', 0
    if fin and fin < today:
        status = 'late' if (today - fin).days > grace_days else 'risk'
        return status, 100
    span = max(((fin - start).days if (fin and start) else 1), 1)
    expected = round(min(1, max(0, (today - start).days / span)) * 100) if start else 0
    gap = expected - pct
    return ('late' if gap >= 45 else 'risk' if gap >= 15 else 'ontrack'), expected


# ───────────────────────── lectura MPXJ ─────────────────────────

def start_jvm_or_die():
    try:
        import jpype
        import mpxj  # noqa: F401  (añade los .jar de MPXJ al classpath)
        if not jpype.isJVMStarted():
            jpype.startJVM()
    except Exception as e:  # pragma: no cover
        sys.exit(
            "error: no pude iniciar la JVM de MPXJ.\n"
            "  Para leer archivos de cronograma necesitas:\n"
            "    · Java 17+        (macOS: brew install openjdk · Ubuntu: apt install default-jre)\n"
            "    · pip install mpxj JPype1\n"
            "  Para probar la herramienta sin Java:  plan-galaxy --demo\n"
            f"  Detalle: {e}")


def parse_project(path, gx_id, gx_name, hue, cfg):
    from org.mpxj.reader import UniversalProjectReader
    p = UniversalProjectReader().read(str(path))
    if p is None:
        sys.exit(f"error: no pude leer '{path}' — ¿formato soportado por MPXJ?")
    tasks = [t for t in p.getTasks() if t.getName() is not None]
    if not tasks:
        sys.exit(f"error: '{path}' no contiene tareas")
    root = next(t for t in tasks if int(t.getOutlineLevel() or 0) == 0)

    # descender por la cadena de envoltorios de hijo único
    node = root
    while len(list(node.getChildTasks())) == 1 and \
            list(list(node.getChildTasks())[0].getChildTasks()):
        node = list(node.getChildTasks())[0]

    # sistemas: capítulos del plan, divididos adaptativamente si son muy grandes
    systems = []
    queue = [(c, None) for c in node.getChildTasks() if list(c.getChildTasks())]
    direct_root = [c for c in node.getChildTasks() if not list(c.getChildTasks())]
    if direct_root:
        systems.append({'summary': None, 'direct': direct_root,
                        'name': f'{gx_name} · general', 'sector': None, 'uid': 'root'})
    while queue:
        cand, sector = queue.pop(0)
        lv = leaves(cand)
        subsums = [c for c in cand.getChildTasks() if list(c.getChildTasks())]
        if len(lv) > cfg.split_threshold and subsums:
            for c in subsums:
                queue.append((c, clean(cand.getName())))
            direct = [c for c in cand.getChildTasks() if not list(c.getChildTasks())]
            if direct:
                systems.append({'summary': None, 'direct': direct,
                                'name': clean(cand.getName()) + ' · general',
                                'sector': sector, 'uid': f"{cand.getUniqueID()}g"})
        else:
            systems.append({'summary': cand, 'direct': None,
                            'name': clean(cand.getName()), 'sector': sector,
                            'uid': str(cand.getUniqueID())})

    proj_finish = max((d2date(t.getFinish()) for t in tasks if t.getFinish()),
                     default=cfg.today)
    out_sys, out_tasks = [], []
    for s in systems:
        sid = f"{gx_id}s{s['uid']}"
        out_sys.append({'id': sid, 'gx': gx_id, 'name': s['name'], 'sector': s['sector']})
        lv = s['direct'] if s['direct'] is not None else leaves(s['summary'])
        for t in lv:
            uid = f"{gx_id}_{t.getUniqueID()}"
            start, fin = d2date(t.getStart()), d2date(t.getFinish())
            dur = t.getDuration()
            dur_d = round(float(dur.getDuration())) if dur else 0
            pct = float(t.getPercentageComplete() or 0)
            slack = t.getTotalSlack()
            slack_d = round(float(slack.getDuration())) if slack is not None else None
            # responsable: campo TextoN → recursos asignados → —
            owner = clean(t.getText(cfg.owner_field)) or '; '.join(
                clean(a.getResource().getName()) for a in (t.getResourceAssignments() or [])
                if a.getResource() and a.getResource().getName()) or '—'
            if len(owner) > 34:
                owner = owner.split(';')[0].strip() + ' +'
            deps = [f"{gx_id}_{r.getPredecessorTask().getUniqueID()}"
                    for r in (t.getPredecessors() or [])]
            # ruta crítica: "lo que sostiene la fecha" — tareas incompletas que
            # terminan en la ventana final del plan. (Los planes reales suelen
            # tener pocas dependencias enlazadas, así que la holgura de Project
            # no discrimina.)
            critical = pct < 100 and fin is not None and \
                (proj_finish - fin).days <= cfg.crit_window
            status, expected = semaforo(pct, start, fin, cfg.today, cfg.grace_days)
            out_tasks.append({'id': uid, 'sys': sid, 'name': clean(t.getName()),
                'owner': owner, 'dur': dur_d, 'deps': deps, 'progress': round(pct),
                'type': 'hito' if (bool(t.getMilestone()) or dur_d == 0) else 'tarea',
                'startS': fmt(start), 'finS': fmt(fin),
                'start': start.isoformat() if start else None,
                'fin': fin.isoformat() if fin else None,
                'slack': slack_d, 'critical': critical,
                'status': status, 'expected': expected})
    return {'id': gx_id, 'name': gx_name, 'hue': hue}, out_sys, out_tasks, proj_finish


# ───────────────────────── modo demo (sin Java) ─────────────────────────

# Universo de ejemplo cuidadosamente diseñado para mostrar TODAS las
# capacidades: los cinco tipos de mundo (completada · en curso · en riesgo ·
# atrasada · pendiente), hitos (cristales), dos galaxias con salud contrastada
# y un desenlace común que forma la constelación de la ruta crítica.
#
# Cada tarea es (nombre, inicio_offset, duración, %avance, responsable) donde
# inicio_offset son días relativos a --today (negativo = pasado). Un hito es
# duración 0. Los estados se derivan de fechas + avance, así que colocamos las
# tareas en la línea de tiempo para provocar cada estado de forma deliberada.
DEMO_GALAXIES = [
    ('Programa Helios', [   # el carve-out: bajo presión, recuperándose
        ('Tecnología', [
            ('Inventario de sistemas',              -58, 12, 100, 'Ada Lovelace'),
            ('Separación de red y datacenter',      -30, 45,  44, 'Alan Turing'),
            ('Endurecimiento de ciberseguridad',    -30, 20,  35, 'Katherine Johnson'),
            ('Migración de datos productiva',       -50, 96,   4, 'Grace Hopper'),
            ('Corte y puesta en marcha (go-live)',   52,  0,   0, 'Alan Turing'),
        ]),
        ('Operaciones', [
            ('Mapa de procesos objetivo',           -50, 14, 100, 'María Ríos'),
            ('Selección de proveedores logísticos', -40, 25,  40, 'Diego Salas'),
            ('Manuales operativos y SLAs',          -20, 40,  30, 'Camila Restrepo'),
            ('Transición del centro de servicios',    8, 30,   0, 'María Ríos'),
        ]),
        ('Legal y Regulatorio', [
            ('Due diligence legal',                 -60, 20, 100, 'Jorge Luis Borges'),
            ('Contratos de transición (TSA)',       -25, 35,  70, 'Katherine Johnson'),
            ('Aprobaciones regulatorias',           -50, 100,  5, 'Ada Lovelace'),
            ('Firma y cierre legal',                 55,  0,   0, 'Jorge Luis Borges'),
        ]),
        ('Finanzas', [
            ('Balances de apertura',                -45, 18, 100, 'Grace Hopper'),
            ('Modelo de presupuesto standalone',    -15, 28,  55, 'Camila Restrepo'),
            ('Tesorería y bancos independientes',    -8, 40,  30, 'Diego Salas'),
            ('Cierre financiero Día 1 (hito)',       50,  0,   0, 'Grace Hopper'),
        ]),
        ('Personas y RR. HH.', [
            ('Transferencia de empleados',          -35, 30, 100, 'María Ríos'),
            ('Comunicación y gestión del cambio',   -20, 50,  52, 'Camila Restrepo'),
            ('Plan de nómina independiente',        -12, 35,  12, 'Alan Turing'),
        ]),
    ]),
    ('Integración Aurora', [   # la integración: más sana, en marcha
        ('Comercial', [
            ('Estrategia de marca unificada',       -40, 20, 100, 'Camila Restrepo'),
            ('Migración de clientes y CRM',         -15, 40,  66, 'Diego Salas'),
            ('Catálogo y precios integrados',        -5, 35,  40, 'María Ríos'),
        ]),
        ('Producto e Ingeniería', [
            ('Unificación de plataforma',           -30, 55,  60, 'Alan Turing'),
            ('APIs y single sign-on',               -10, 45,  35, 'Ada Lovelace'),
            ('Lanzamiento de producto conjunto (hito)', 48, 0, 0, 'Grace Hopper'),
        ]),
        ('Personas', [
            ('Armonización de beneficios',          -25, 30,  85, 'Katherine Johnson'),
            ('Onboarding cultural',                 -18, 40,  58, 'Jorge Luis Borges'),
        ]),
        ('Oficina de Integración (PMO)', [
            ('Gobierno del programa',               -55, 60,  90, 'Ada Lovelace'),
            ('Realización de sinergias',            -10, 60,   2, 'Diego Salas'),
            ('Cierre de la integración (hito)',      52,  0,   0, 'Ada Lovelace'),
        ]),
    ]),
]


def demo_plan(cfg):
    """Universo sintético para probar la visualización sin archivos ni Java."""
    today = cfg.today
    galaxies, systems, tasks = [], [], []
    uid = 0
    for gi, (gname, gsystems) in enumerate(DEMO_GALAXIES):
        galaxies.append({'id': f'g{gi}', 'name': gname, 'hue': HUES[gi % len(HUES)]})
        for si, (sname, ts) in enumerate(gsystems):
            sid = f"g{gi}s{si}"
            systems.append({'id': sid, 'gx': f'g{gi}', 'name': sname, 'sector': None})
            prev = None
            for (name, start_off, dur, pct, owner) in ts:
                uid += 1
                start = today + dt.timedelta(days=start_off)
                fin = start + dt.timedelta(days=dur)  # dur 0 = hito
                status, expected = semaforo(pct, start, fin, today, cfg.grace_days)
                tid = f"g{gi}_{uid}"
                tasks.append({'id': tid, 'sys': sid, 'name': name, 'owner': owner,
                    'dur': dur, 'deps': [prev] if prev else [],
                    'progress': pct, 'type': 'hito' if dur == 0 else 'tarea',
                    'startS': fmt(start), 'finS': fmt(fin),
                    'start': start.isoformat(), 'fin': fin.isoformat(),
                    'slack': None, 'critical': False,
                    'status': status, 'expected': expected})
                prev = tid
    finish = max(dt.date.fromisoformat(t['fin']) for t in tasks)
    for t in tasks:  # críticas: incompletas que terminan al final
        t['critical'] = t['progress'] < 100 and \
            (finish - dt.date.fromisoformat(t['fin'])).days <= cfg.crit_window
    return galaxies, systems, tasks, [finish]


# ───────────────────────── main ─────────────────────────

def build_parser():
    ap = argparse.ArgumentParser(
        prog='plan-galaxy', description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('projects', nargs='*', metavar='PLAN',
        help='archivos de cronograma (.mpp, .xml MSPDI, .xer, …); cada uno = una galaxia')
    ap.add_argument('--demo', action='store_true',
        help='generar un universo de ejemplo (no requiere Java ni archivos)')
    ap.add_argument('-o', '--output', default='universo.html',
        help='HTML de salida (autocontenido) [universo.html]')
    ap.add_argument('--open', action='store_true',
        help='abrir el resultado en el navegador al terminar')
    ap.add_argument('--names', default=None,
        help='nombres de galaxia separados por coma (por defecto: nombre del archivo)')
    ap.add_argument('--title', default=None,
        help='título del encabezado (por defecto: nombres unidos con ·)')
    ap.add_argument('--subtitle', default=None, help='subtítulo del encabezado')
    ap.add_argument('--today', default=None, metavar='YYYY-MM-DD',
        help='fecha de corte para el semáforo [hoy]')
    ap.add_argument('--split-threshold', type=int, default=30, metavar='N',
        help='capítulos con más de N hojas se dividen en sub-capítulos [30]')
    ap.add_argument('--crit-window', type=int, default=15, metavar='DÍAS',
        help='ventana final del plan que define la ruta crítica [15]')
    ap.add_argument('--grace-days', type=int, default=7, metavar='DÍAS',
        help='días de retraso tolerados antes de marcar "atrasada" [7]')
    ap.add_argument('--owner-field', type=int, default=10, metavar='N',
        help='campo TextoN de Project con el responsable [10]')
    ap.add_argument('--template', default=None,
        help='plantilla HTML alternativa (por defecto: la incluida en el paquete)')
    ap.add_argument('--json', dest='json_out', default=None, metavar='RUTA',
        help='además, escribir el JSON normalizado del plan')
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    if not args.projects and not args.demo:
        build_parser().print_help()
        print("\nsugerencia: prueba `plan-galaxy --demo --open`", file=sys.stderr)
        return 2
    args.today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()

    if args.template:
        tpl = Path(args.template).read_text(encoding='utf-8')
    else:
        tpl = (resources.files('plan_galaxy') / 'template' /
               'galaxy_template.html').read_text(encoding='utf-8')
    if MARKER not in tpl:
        sys.exit('error: la plantilla no contiene el marcador /*__PLAN__*/')

    if args.demo:
        galaxies, systems, tasks, finishes = demo_plan(args)
        names = [g['name'] for g in galaxies]
        print('  · modo demo: universo sintético de ejemplo', file=sys.stderr)
    else:
        for f in args.projects:
            if not Path(f).is_file():
                sys.exit(f"error: no existe '{f}'")
        names = [n.strip() for n in args.names.split(',')] if args.names else \
            [re.sub(r'\s*\(\d+\)$', '', Path(f).stem) for f in args.projects]
        if len(names) != len(args.projects):
            sys.exit('error: --names debe tener tantos nombres como archivos')
        print('Iniciando JVM (MPXJ)…', file=sys.stderr)
        start_jvm_or_die()
        galaxies, systems, tasks, finishes = [], [], [], []
        for i, (f, name) in enumerate(zip(args.projects, names)):
            g, s, t, fin = parse_project(f, f'g{i}', name, HUES[i % len(HUES)], args)
            galaxies.append(g); systems.extend(s); tasks.extend(t); finishes.append(fin)
            print(f"  · {name}: {len(t)} tareas en {len(s)} sistemas "
                  f"(fin del plan {fin})", file=sys.stderr)

    epoch = min(dt.date.fromisoformat(t['start']) for t in tasks if t['start'])
    finish = max(finishes)
    for t in tasks:
        t['es'] = (dt.date.fromisoformat(t['start']) - epoch).days if t['start'] else 0
        t['ef'] = (dt.date.fromisoformat(t['fin']) - epoch).days if t['fin'] else t['es']
        del t['start']; del t['fin']

    finals = sorted([t for t in tasks if t['critical'] and t['progress'] < 100],
                    key=lambda t: -t['ef'])
    title = args.title or ' · '.join(names)
    plan = {
        'title': html.escape(title),
        'galaxies': galaxies, 'systems': systems, 'tasks': tasks,
        'endDay': (finish - epoch).days,
        'todayDay': (args.today - epoch).days,
        'daysLeft': (finish - args.today).days,
        'finishS': fmt(finish),
        'finalTaskId': finals[0]['id'] if finals else None,
        'subtitle': args.subtitle or
            f"{len(tasks)} tareas · {len(systems)} sistemas · corte al {fmt(args.today)}",
    }

    out = Path(args.output)
    out.write_text(tpl.replace(MARKER, json.dumps(plan, ensure_ascii=False,
                                                  separators=(',', ':'))),
                   encoding='utf-8')
    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps(plan, ensure_ascii=False, indent=1), encoding='utf-8')

    crit = sum(1 for t in tasks if t['critical'])
    late = sum(1 for t in tasks if t['status'] == 'late')
    print(f"✔ {out}  —  {len(tasks)} tareas · {crit} en ruta crítica · "
          f"{late} atrasadas · fin del plan {fmt(finish)}", file=sys.stderr)
    if args.open:
        webbrowser.open(out.resolve().as_uri())
    return 0


if __name__ == '__main__':
    sys.exit(main())
