FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive

# 1. Install Tools with Cache
# We cache /var/cache/apt (where .deb files are stored) 
# and /var/lib/apt (where package lists are stored)
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
	--mount=type=cache,target=/var/lib/apt,sharing=locked \
	apt-get update && apt-get install -y \
	build-essential \
	g++ gcc \
	python3 \
	python3-pip \
	python3-yaml \
	vim tree \
	&& rm -rf /var/lib/apt/lists/*

# 2. Inject the "Core" Logic
WORKDIR /clab/core
COPY core/ .

# 3. Default Student Directory
WORKDIR /home/labDirectory

CMD ["tail", "-f", "/dev/null"]
