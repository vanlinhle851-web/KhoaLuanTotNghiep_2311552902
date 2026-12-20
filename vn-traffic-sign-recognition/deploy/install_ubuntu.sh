#!/usr/bin/env bash
# Cài VN-TSR lên một VPS Ubuntu: user dịch vụ, mã nguồn, venv, file .env khung, systemd, Nginx, lịch sao lưu.
# [ĐỀ XUẤT] Chưa chạy trên server thật (chưa được cấp quyền) — xem docs/deployment/VPS_OPERATIONS.md.
#
# MẶC ĐỊNH CHỈ IN LỆNH (dry-run). Thêm --apply để thực thi, và chỉ sau khi kế hoạch đã được duyệt.
#
#   DOMAIN=vntsr.example.edu.vn REPO_URL=git@github.com:<owner>/<repo>.git REF=<tag-hoac-commit> \
#     bash deploy/install_ubuntu.sh                 # xem kế hoạch
#   sudo -E bash deploy/install_ubuntu.sh --apply   # thực thi (cùng các biến trên)
#   ... UFW=1 ...                                   # thêm bước bật firewall (OpenSSH được mở TRƯỚC)
#
# Không làm: apt upgrade, xin chứng chỉ HTTPS, tắt đăng nhập SSH bằng mật khẩu, điền secret.
set -euo pipefail

APPLY=0
[[ "${1:-}" == "--apply" ]] && APPLY=1

DOMAIN="${DOMAIN:-<DOMAIN>}"
REPO_URL="${REPO_URL:-<REPO_URL>}"
REF="${REF:-<TAG_HOAC_COMMIT>}"
APP_ROOT="${APP_ROOT:-/opt/vntsr}"
SVC_USER="${SVC_USER:-vntsr}"
PORT="${PORT:-8000}"
PY="${PY:-python3.11}"          # docs/08 chỉ kiểm chứng Python 3.11
UFW="${UFW:-0}"
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

say()  { printf '\n== %s\n' "$*"; }
run()  {                          # in lệnh; chỉ thực thi khi --apply
  if [[ $APPLY == 1 ]]; then printf '+ %s\n' "$*"; bash -c "$*"; else printf '[dry-run] %s\n' "$*"; fi
}
fail() { printf 'LỖI: %s\n' "$*" >&2; exit 1; }

render() {                        # thay placeholder trong file mẫu của deploy/ rồi cài vào đích
  local src="$1" dst="$2"
  run "sed -e 's#__APP_ROOT__#${APP_ROOT}#g' -e 's#__SVC_USER__#${SVC_USER}#g' -e 's#__PORT__#${PORT}#g' -e 's#__DOMAIN__#${DOMAIN}#g' '${SRC_DIR}/${src}' > '${dst}'"
}

if [[ $APPLY == 1 ]]; then
  [[ $EUID -eq 0 ]] || fail "--apply cần chạy bằng sudo."
  [[ -r /etc/os-release ]] && grep -qi '^ID=ubuntu' /etc/os-release || fail "Script chỉ dành cho Ubuntu."
  for v in DOMAIN REPO_URL REF; do [[ "${!v}" != \<* ]] || fail "Chưa đặt biến $v."; done
else
  echo "CHẾ ĐỘ DRY-RUN: không thay đổi gì trên máy này. Thêm --apply để thực thi."
fi

say "0. Khảo sát (chỉ đọc) — đối chiếu với docs/deployment/VPS_OPERATIONS.md mục 3"
run "hostname; lsb_release -ds; nproc; free -h; df -h /; ss -lntup | grep -E ':(80|443|${PORT})\\b' || true"

say "1. Gói hệ thống (không apt upgrade)"
run "apt-get update"
run "apt-get install -y git nginx sqlite3 ${PY} ${PY}-venv"

say "2. User dịch vụ và thư mục (dữ liệu nằm ngoài thư mục mã nguồn để rollback không đụng dữ liệu)"
run "id -u ${SVC_USER} >/dev/null 2>&1 || adduser --system --group --home ${APP_ROOT} ${SVC_USER}"
run "install -d -o ${SVC_USER} -g ${SVC_USER} -m 750 ${APP_ROOT} ${APP_ROOT}/data ${APP_ROOT}/data/storage ${APP_ROOT}/backups"

say "3. Mã nguồn (repo private: dùng deploy key chỉ đọc của riêng repo này, không dùng token cá nhân)"
run "[ -d ${APP_ROOT}/app/.git ] || sudo -u ${SVC_USER} git clone ${REPO_URL} ${APP_ROOT}/app"
run "sudo -u ${SVC_USER} git -C ${APP_ROOT}/app fetch --tags && sudo -u ${SVC_USER} git -C ${APP_ROOT}/app checkout ${REF}"
run "git -C ${APP_ROOT}/app rev-parse HEAD | tee ${APP_ROOT}/DEPLOYED_COMMIT"

say "4. Môi trường Python (server không có GPU: PyTorch bản CPU, cài TRƯỚC requirements.txt)"
run "sudo -u ${SVC_USER} ${PY} -m venv ${APP_ROOT}/app/.venv"
run "sudo -u ${SVC_USER} ${APP_ROOT}/app/.venv/bin/pip install --upgrade pip"
run "sudo -u ${SVC_USER} ${APP_ROOT}/app/.venv/bin/pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cpu"
run "sudo -u ${SVC_USER} ${APP_ROOT}/app/.venv/bin/pip install -r ${APP_ROOT}/app/requirements.txt"

say "5. File .env khung (quyền 600). Secret để dạng chú thích: production TỪ CHỐI khởi động cho tới khi người vận hành tự điền (BE-01, S-15)"
ENV_SKELETON="VNTSR_ENV=production
VNTSR_DEVICE=cpu
VNTSR_DATABASE_URL=sqlite:///${APP_ROOT}/data/vntsr.db
VNTSR_STORAGE_DIR=${APP_ROOT}/data/storage
VNTSR_CORS_ORIGINS=https://${DOMAIN}
VNTSR_LOG_LEVEL=INFO
# Điền trên server, không commit, không gửi qua chat:
#   VNTSR_SECRET_KEY=      (chuỗi ngẫu nhiên từ 32 ký tự, ví dụ kết quả của: openssl rand -hex 32)
#   VNTSR_ADMIN_PASSWORD=  (từ 8 ký tự)
#   VNTSR_DEMO_PASSWORD=   (từ 8 ký tự)"
run "[ -f ${APP_ROOT}/.env ] || { install -o ${SVC_USER} -g ${SVC_USER} -m 600 /dev/null ${APP_ROOT}/.env && printf '%s\n' \"${ENV_SKELETON}\" > ${APP_ROOT}/.env; }"

say "6. Trọng số model + giao diện đã build: KHÔNG có trong Git, chép từ máy phát triển (chạy trên máy phát triển):"
echo "   rsync -av artifacts/models/ <SSH_USER>@${DOMAIN}:/tmp/vntsr-models/     # best.pt của từng model + registry.json"
echo "   rsync -av frontend/dist/    <SSH_USER>@${DOMAIN}:/tmp/vntsr-dist/"
echo "   Rồi trên server (user ${SVC_USER} không đăng nhập SSH được):"
echo "   sudo rsync -a --chown=${SVC_USER}:${SVC_USER} /tmp/vntsr-models/ ${APP_ROOT}/app/artifacts/models/"
echo "   sudo rsync -a --chown=${SVC_USER}:${SVC_USER} /tmp/vntsr-dist/   ${APP_ROOT}/app/frontend/dist/"

say "7. systemd: dịch vụ chính + lịch sao lưu hằng ngày"
render systemd/vntsr.service        /etc/systemd/system/vntsr.service
render systemd/vntsr-backup.service /etc/systemd/system/vntsr-backup.service
render systemd/vntsr-backup.timer   /etc/systemd/system/vntsr-backup.timer
run "systemd-analyze verify /etc/systemd/system/vntsr.service /etc/systemd/system/vntsr-backup.service /etc/systemd/system/vntsr-backup.timer"
run "systemctl daemon-reload && systemctl enable vntsr.service vntsr-backup.timer"
run "if grep -Eq '^VNTSR_SECRET_KEY=.{32,}' ${APP_ROOT}/.env; then systemctl restart vntsr.service && systemctl start vntsr-backup.timer; else echo 'Chưa điền secret trong ${APP_ROOT}/.env — chưa khởi động vntsr.'; fi"

say "8. Nginx reverse proxy (app chỉ lắng nghe 127.0.0.1:${PORT})"
render nginx/vntsr.conf /etc/nginx/sites-available/vntsr
run "ln -sf /etc/nginx/sites-available/vntsr /etc/nginx/sites-enabled/vntsr"
run "nginx -t && systemctl reload nginx"

say "9. Firewall (chỉ khi UFW=1): OpenSSH được mở TRƯỚC khi bật"
if [[ $UFW == 1 ]]; then
  run "ufw allow OpenSSH && ufw allow 'Nginx Full' && ufw --force enable && ufw status verbose"
else
  echo "   Bỏ qua. Bật bằng tay theo docs/deployment/VPS_OPERATIONS.md mục 10, hoặc chạy lại với UFW=1."
fi

say "10. HTTPS: KHÔNG tự động. Kiểm tra 'dig +short ${DOMAIN}' trỏ đúng IP rồi làm theo hướng dẫn chính thức của Certbot cho Nginx trên Ubuntu."

say "11. Health check"
run "curl -fsS http://127.0.0.1:${PORT}/api/v1/health && echo && systemctl is-active vntsr.service"

echo
echo "Xong. Cổng ứng dụng không mở ra Internet; truy cập qua http(s)://${DOMAIN}/."
