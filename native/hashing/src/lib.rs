use pyo3::exceptions::PyIOError;
use pyo3::prelude::*;
use sha2::{Digest, Sha256};
use std::fs::File;
use std::io::{BufReader, Read};
use std::path::Path;

const CHUNK_SIZE: usize = 1024 * 1024;

#[pyfunction]
fn sha256_bytes(data: Vec<u8>) -> String {
    format!("{:x}", Sha256::digest(&data))
}

#[pyfunction]
fn sha256_file(path: &str) -> PyResult<String> {
    let file = File::open(Path::new(path))
        .map_err(|err| PyIOError::new_err(format!("cannot open file for hashing: {err}")))?;
    let mut reader = BufReader::with_capacity(CHUNK_SIZE, file);
    let mut buffer = vec![0u8; CHUNK_SIZE];
    let mut hasher = Sha256::new();
    loop {
        let count = reader.read(&mut buffer)
            .map_err(|err| PyIOError::new_err(format!("cannot read file for hashing: {err}")))?;
        if count == 0 { break; }
        hasher.update(&buffer[..count]);
    }
    Ok(format!("{:x}", hasher.finalize()))
}

#[pymodule]
fn mvpc_native_hashing(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(sha256_bytes, m)?)?;
    m.add_function(wrap_pyfunction!(sha256_file, m)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::Write;

    #[test]
    fn known_sha256_vectors() {
        assert_eq!(sha256_bytes(Vec::new()), "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855");
        assert_eq!(sha256_bytes(b"abc".to_vec()), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");
    }

    #[test]
    fn streaming_file_hash_matches_memory() {
        let mut file = tempfile::NamedTempFile::new().unwrap();
        let bytes = vec![0xA5u8; CHUNK_SIZE + 19];
        file.write_all(&bytes).unwrap();
        assert_eq!(sha256_file(file.path().to_str().unwrap()).unwrap(), sha256_bytes(bytes));
    }
}
