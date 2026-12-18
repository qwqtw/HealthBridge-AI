FROM node:24-bookworm-slim@sha256:115c0283a4266dd3efe6c0cd3841738842d8fd66fb8b4fd2eebbaee2ff7d27b8
WORKDIR /web
RUN chown node /web
USER node
COPY --chown=node package*.json ./
RUN npm ci --no-fund --no-audit
COPY --chown=node . .
CMD ["npm","run","dev"]
