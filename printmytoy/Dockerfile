FROM python:3.13-slim
WORKDIR /app
RUN pip install --no-cache-dir --only-binary=:all: manifold3d==4.0.0 numpy==2.5.5
COPY armature/ armature/
COPY studies/maintenance/*.py studies/maintenance/
COPY printmytoy/robots/ printmytoy/robots/
COPY printmytoy/scripts/*.py printmytoy/scripts/
COPY printmytoy/geometry/*.py printmytoy/geometry/
ENV CAD_HOST=0.0.0.0 CAD_PORT=8080 OPENBLAS_NUM_THREADS=1
EXPOSE 8080
USER 65534
CMD ["python","-B","-m","printmytoy.geometry.server"]
