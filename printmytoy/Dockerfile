FROM python:3.13-slim
WORKDIR /app
RUN pip install --no-cache-dir --only-binary=:all: manifold3d==4.0.0 numpy==2.5.5
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/browsers HOME=/tmp
COPY printmytoy/node_modules/playwright-core/ /app/printmytoy/node_modules/playwright-core/
RUN apt-get update && apt-get install -y --no-install-recommends nodejs && \
    node printmytoy/node_modules/playwright-core/cli.js install --with-deps --only-shell chromium && \
    rm -rf /var/lib/apt/lists/*
COPY printmytoy/scripts/render-card.mjs printmytoy/scripts/
COPY printmytoy/dist/ printmytoy/dist/
COPY armature/ armature/
COPY studies/maintenance/*.py studies/maintenance/
COPY printmytoy/robots/ printmytoy/robots/
COPY printmytoy/scripts/*.py printmytoy/scripts/
COPY printmytoy/geometry/*.py printmytoy/geometry/
ENV CAD_HOST=0.0.0.0 CAD_PORT=8080 OPENBLAS_NUM_THREADS=1
EXPOSE 8080
USER 65534
CMD ["python","-B","-m","printmytoy.geometry.server"]
