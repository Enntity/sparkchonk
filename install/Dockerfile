# SPDX-License-Identifier: AGPL-3.0-only
# Native JSONL backend only. Build with the release examples directory as context.
FROM nvidia/cuda:13.4.1-runtime-ubuntu24.04@sha256:2eaf346843c93ae617a718818f4a804e2c46c0d97a85392212ec5b310ee57962
COPY --chmod=0755 nemochonk /usr/local/bin/nemochonk
ENTRYPOINT ["/usr/local/bin/nemochonk"]
