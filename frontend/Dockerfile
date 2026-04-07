# 使用轻量级的 Nginx 镜像作为基础
FROM ccr.ccs.tencentyun.com/bookway-studio/nginx:alpine

# 设置工作目录
WORKDIR /usr/share/nginx/html

# 删除 Nginx 默认的静态文件
RUN rm -rf ./*

# 将当前目录下的所有前端文件拷贝到 Nginx 的默认公开目录
COPY . .

# 暴露 80 端口
EXPOSE 80

# 启动 Nginx
CMD ["nginx", "-g", "daemon off;"]