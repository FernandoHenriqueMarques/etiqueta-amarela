#!/bin/bash
# Navegador remoto (noVNC) no MAC MINI SERVER para fazer o login do ML pelo celular/PC da rede de casa.
#   ./remoto.sh iniciar   -> sobe tela virtual + VNC (com senha) + noVNC na porta 6080 + login
#   ./remoto.sh parar     -> salva a sessão e desliga tudo
set -u
cd "$(dirname "$0")"
TELA=${OFERTAS_TELA:-720x1280}
RUN=data/remoto; mkdir -p "$RUN"; chmod 700 data "$RUN"

parar() {
  for p in login novnc vnc xvfb; do
    if [ -f "$RUN/$p.pid" ]; then
      pid=$(cat "$RUN/$p.pid"); kill "$pid" 2>/dev/null
      # o login fecha o navegador e ainda exporta a sessão: esperar até 90 s
      [ "$p" = login ] && for _ in $(seq 90); do kill -0 "$pid" 2>/dev/null || break; sleep 1; done
    fi
    rm -f "$RUN/$p.pid"
  done
  rm -f "$RUN/senha"
  echo "Desligado."
}

case "${1:-}" in
  iniciar)
    parar >/dev/null
    Xvfb :99 -screen 0 "${TELA}x24" -nolisten tcp >"$RUN/xvfb.log" 2>&1 & echo $! >"$RUN/xvfb.pid"
    sleep 2
    SENHA=$(tr -dc 'a-z0-9' </dev/urandom | head -c 8)
    x11vnc -storepasswd "$SENHA" "$RUN/senha" >/dev/null 2>&1
    x11vnc -display :99 -localhost -rfbport 5999 -rfbauth "$RUN/senha" -forever -shared -quiet \
      >"$RUN/vnc.log" 2>&1 & echo $! >"$RUN/vnc.pid"
    websockify --web /usr/share/novnc 6080 127.0.0.1:5999 >"$RUN/novnc.log" 2>&1 & echo $! >"$RUN/novnc.pid"
    DISPLAY=:99 OFERTAS_TELA=$TELA nohup .venv/bin/python -m ofertas_bot login >"$RUN/login.log" 2>&1 &
    echo $! >"$RUN/login.pid"
    sleep 3
    IP=$(hostname -I | awk '{print $1}')
    echo "Abra: http://$IP:6080/vnc.html?autoconnect=1&resize=scale"
    echo "Senha do VNC (só desta vez): $SENHA"
    ;;
  parar) parar ;;
  *) echo "uso: $0 iniciar|parar"; exit 1 ;;
esac
