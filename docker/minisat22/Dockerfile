FROM python:3.11-slim@sha256:db3ff2e1800a8581e2c48a27c3995339d47bdf046da21c7627accd3d51053a93

# Match the PySAT release used by the Windows experiment, on Linux.
RUN python -m pip install --no-cache-dir python-sat==1.9.dev21 psutil==7.2.2 six==1.17.0
ENV PYTHONPATH=/workspace/src PYTHONUNBUFFERED=1
WORKDIR /workspace
ENTRYPOINT ["python", "-u", "scripts/rerun_full_minisat22.py"]
