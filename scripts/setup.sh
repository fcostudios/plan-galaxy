#!/usr/bin/env bash
# ══════════════════════════════════════════════════════════════════
#  plan-galaxy · instalación y diagnóstico en UN paso
#
#    ./scripts/setup.sh            instala y verifica todo
#    ./scripts/setup.sh --doctor   solo diagnóstico, no instala nada
# ══════════════════════════════════════════════════════════════════
set -u
cd "$(dirname "$0")/.."

DOCTOR=0; [ "${1:-}" = "--doctor" ] && DOCTOR=1
OK=0; WARN=0; FAIL=0
ok()   { printf "  ✅ %s\n" "$1"; OK=$((OK+1)); }
warn() { printf "  ⚠️  %s\n" "$1"; WARN=$((WARN+1)); }
fail() { printf "  ❌ %s\n" "$1"; FAIL=$((FAIL+1)); }

echo "── plan-galaxy · diagnóstico ──────────────────────────────"

# Python ≥ 3.10
if command -v python3 >/dev/null 2>&1; then
  PYV=$(python3 -c 'import sys; print(f"{sys.version_info[0]}.{sys.version_info[1]}")')
  if python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)'; then
    ok "Python $PYV"
  else
    fail "Python $PYV — se requiere 3.10+ (instala desde python.org o tu gestor)"
  fi
else
  fail "python3 no encontrado — instala Python 3.10+"
fi

# pip
if python3 -m pip --version >/dev/null 2>&1; then
  ok "pip disponible"
else
  fail "pip no disponible — instala con: python3 -m ensurepip --upgrade"
fi

# Java ≥ 17 (solo necesario para leer archivos reales; el demo no lo usa)
if command -v java >/dev/null 2>&1; then
  JV=$(java -version 2>&1 | grep -m1 -E '(openjdk|java) version' | sed -E 's/.*"([0-9]+)[^"]*".*/\1/')
  case "$JV" in (*[!0-9]*|"") JV=0;; esac
  if [ "$JV" -ge 17 ]; then
    ok "Java $JV"
  elif [ "$JV" -gt 0 ]; then
    warn "Java $JV encontrado — se recomienda 17+ para leer .mpp"
  else
    warn "no pude determinar la versión de Java (java -version)"
  fi
else
  warn "Java no encontrado — necesario SOLO para leer planes reales (.mpp/.xer)"
  case "$(uname -s)" in
    Darwin) echo "        → macOS:  brew install openjdk" ;;
    Linux)  echo "        → Ubuntu: sudo apt install default-jre" ;;
    *)      echo "        → https://adoptium.net" ;;
  esac
  echo "        El modo demo funciona sin Java:  plan-galaxy --demo --open"
fi

# Instalación
if [ "$DOCTOR" -eq 0 ] && [ "$FAIL" -eq 0 ]; then
  echo "── instalando plan-galaxy ─────────────────────────────────"
  if python3 -m pip install -e . --quiet 2>/dev/null || \
     python3 -m pip install -e . --user --quiet 2>/dev/null || \
     python3 -m pip install -e . --break-system-packages --quiet; then
    ok "paquete instalado (pip install -e .)"
  else
    fail "no pude instalar el paquete — revisa los mensajes de pip"
  fi
fi

# Comando y humo
if command -v plan-galaxy >/dev/null 2>&1 || python3 -c 'import plan_galaxy' 2>/dev/null; then
  ok "comando plan-galaxy disponible"
  echo "── prueba de humo (demo, sin Java) ────────────────────────"
  TMP="${TMPDIR:-/tmp}/plan-galaxy-demo.html"
  if plan-galaxy --demo -o "$TMP" >/dev/null 2>&1 || \
     python3 -m plan_galaxy.cli --demo -o "$TMP" >/dev/null 2>&1; then
    ok "demo generado: $TMP"
  else
    fail "el demo falló — ejecuta a mano: plan-galaxy --demo"
  fi
else
  [ "$DOCTOR" -eq 1 ] && warn "paquete aún no instalado (ejecuta sin --doctor)" \
                       || fail "comando no disponible tras la instalación"
fi

# MPXJ import (solo diagnóstico informativo)
if python3 -c 'import mpxj, jpype' 2>/dev/null; then
  ok "mpxj + JPype1 importan correctamente"
else
  [ "$DOCTOR" -eq 1 ] && warn "mpxj/JPype1 no instalados aún" || \
    warn "mpxj/JPype1 no importan — se instalarán con el paquete"
fi

echo "───────────────────────────────────────────────────────────"
echo "  Resultado: $OK ok · $WARN avisos · $FAIL errores"
if [ "$FAIL" -eq 0 ]; then
  echo "  Siguiente paso:  plan-galaxy --demo --open"
  echo "  Con tu plan:     plan-galaxy \"mi plan.mpp\" --open"
else
  echo "  Corrige los ❌ y vuelve a ejecutar."
fi
exit "$FAIL"
