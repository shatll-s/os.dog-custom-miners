# Pearl reference algorithms

The seed and noise algorithms in `src/pearl_seed.cpp` and `src/pearl_noise.cpp`
are adapted from Pearl Research Labs' reference implementation.
The same reference informs the CUDA transcript calculation.
`src/pearl_noise_gpu.cu` implements the same reference noise generation on CUDA.
The C++ Merkle tree/proof algorithms are adapted from `pearl-blake3/src/merkle.rs`
and `pearl-blake3/src/hasher.rs` at the same reference revision.
Dense configuration serialization and selected-pattern job computation follow
`zk-pow/src/api/proof_utils.rs`, `zk-pow/src/api/sanity_checks.rs` and
`zk-pow/src/ffi/mine.rs`. The independent job test includes original noise
and seed-binding source files and links original `pearl-blake3`.
Dense PlainProof serialization follows `zk-pow/src/ffi/plain_proof.rs`
and the `serde_chunk_vec` serializer in `pearl-blake3/src/merkle.rs`.

Source revision: `85f5f820eb1604cd4b76eea0881a9a5cc07c8eef`.

- https://github.com/pearl-research-labs/pearl/blob/85f5f820eb1604cd4b76eea0881a9a5cc07c8eef/zk-pow/src/api/seed.rs
- https://github.com/pearl-research-labs/pearl/blob/85f5f820eb1604cd4b76eea0881a9a5cc07c8eef/zk-pow/src/circuit/pearl_noise.rs

The applicable copyright and permission notice is in `LICENSES/Pearl-ISC.txt`.
Rust is used only for an optional reference test; it is not a miner dependency.

# BLAKE3 CUDA transcript hashing

The single-block keyed compression in `src/pearl_search.cu` and
`include/cuda_blake3.cuh` follows BLAKE3's
portable implementation and message permutation at tag 1.5.5:
https://github.com/BLAKE3-team/BLAKE3/tree/1.5.5/c
For this adaptation, the upstream CC0 license option is used. Its text is
preserved in `LICENSES/BLAKE3-CC0.txt`.

# Mozilla CA certificate bundle

The Windows package includes unmodified Mozilla root CA certificates from
https://curl.se/ca/cacert.pem as `cacert.pem` (source form), under MPL-2.0.
Certificate copyright and license notices remain in that file. The complete
license is in `LICENSES/Mozilla-MPL-2.0.txt`. Windows system trust, hostname
validation and certificate verification remain enabled.
