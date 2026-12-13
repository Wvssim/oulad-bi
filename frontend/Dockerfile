# Image pour le lancement local complet (docker-compose). Le deploiement
# reel du frontend se fait sur Vercel (build statique), pas via cette image.
FROM node:22-alpine

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"]
