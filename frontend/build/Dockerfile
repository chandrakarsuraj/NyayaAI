FROM node:24-alpine

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY index.html vite.config.ts tsconfig.json ./
COPY src ./src
COPY build/entry.sh /entry.sh
RUN chmod +x /entry.sh

EXPOSE 5173
ENTRYPOINT ["/entry.sh"]
