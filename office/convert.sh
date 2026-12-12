set -eu
case "$1" in docx|xlsx|pptx) ;; *) exit 2;; esac
cat > "input.$1"
soffice --headless --norestore --convert-to pdf "input.$1" >&2
cat input.pdf
