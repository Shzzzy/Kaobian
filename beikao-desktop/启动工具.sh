#!/bin/bash
# 一键启动备考学习历程工具（开发模式）：后端 + 前端
cd "$(dirname "$0")"

echo "正在启动后端（http://127.0.0.1:8766）…"
cd backend
python -m pip install -r requirements.txt -q 2>/dev/null
python -m uvicorn app.main:app --host 127.0.0.1 --port 8766 >../backend.log 2>&1 &
BACKEND_PID=$!
cd ..

echo "正在启动前端（http://localhost:5173）…"
npm install -q 2>/dev/null
npm run dev >frontend.log 2>&1 &
FRONTEND_PID=$!

echo ""
echo "✅ 启动完成！请打开浏览器访问： http://localhost:5173"
echo "   API 文档：http://127.0.0.1:8766/docs"
echo "   按 Ctrl+C 关闭两个服务"
echo "$BACKEND_PID $FRONTEND_PID" > .pids

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; rm -f ./.pids; echo '已关闭'" EXIT
wait
