use pyo3::exceptions::{PyIOError, PyValueError};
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


const TRUST_VERDICT_ORDER: [&str; 9] = [
    "UNSAFE_TO_VERIFY",
    "REJECTED",
    "CONFLICTING_VERDICTS",
    "INCONCLUSIVE",
    "HUMAN_ATTESTED",
    "EVIDENCE_SUPPORTED",
    "EXECUTION_OBSERVED",
    "COMPUTATION_VERIFIED",
    "FORMALLY_CHECKED",
];

/// Native equivalent of PolicyManifest.validate().
///
/// Return order and wording intentionally match the Python reference.
#[pyfunction]
fn validate_policy_manifest(
    policy_id: &str,
    version: &str,
    max_timeout_seconds: i64,
    max_memory_mb: i64,
    max_file_size_mb: i64,
    max_process_count: i64,
    allowed_backends: Vec<String>,
    network_allowed: bool,
) -> Vec<String> {
    let mut errors = Vec::new();
    if policy_id.trim().is_empty() {
        errors.push("policy_id is required".to_string());
    }
    if version.trim().is_empty() {
        errors.push("version is required".to_string());
    }
    if max_timeout_seconds <= 0 {
        errors.push("max_timeout_seconds must be > 0".to_string());
    }
    if max_memory_mb <= 0 {
        errors.push("max_memory_mb must be > 0".to_string());
    }
    if max_file_size_mb <= 0 {
        errors.push("max_file_size_mb must be > 0".to_string());
    }
    if max_process_count < 1 {
        errors.push("max_process_count must be >= 1".to_string());
    }
    if allowed_backends.is_empty() {
        errors.push("allowed_backends must not be empty".to_string());
    }
    if network_allowed {
        errors.push("warning: network_allowed=true weakens sandbox guarantees".to_string());
    }
    errors
}

/// Compare trust-verdict levels using the exact Python PolicyManifest order.
#[pyfunction]
fn trust_verdict_meets_minimum(verdict: &str, minimum_verdict: &str) -> PyResult<bool> {
    let rank = |label: &str| TRUST_VERDICT_ORDER.iter().position(|item| *item == label);
    let actual = rank(verdict).ok_or_else(|| {
        PyValueError::new_err(format!("unknown trust verdict: {verdict}"))
    })?;
    let minimum = rank(minimum_verdict).ok_or_else(|| {
        PyValueError::new_err(format!("unknown minimum trust verdict: {minimum_verdict}"))
    })?;
    Ok(actual >= minimum)
}

#[pymodule]
fn mvpc_native_hashing(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(sha256_bytes, m)?)?;
    m.add_function(wrap_pyfunction!(sha256_file, m)?)?;
    m.add_function(wrap_pyfunction!(validate_policy_manifest, m)?)?;
    m.add_function(wrap_pyfunction!(trust_verdict_meets_minimum, m)?)?;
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
    fn policy_manifest_validation_matches_reference_order_and_messages() {
        assert!(validate_policy_manifest(
            "default-v1", "1.0.0", 60, 1024, 100, 1,
            vec!["lean".to_string()], false
        ).is_empty());

        assert_eq!(
            validate_policy_manifest("", "", 0, 0, 0, 0, vec![], true),
            vec![
                "policy_id is required".to_string(),
                "version is required".to_string(),
                "max_timeout_seconds must be > 0".to_string(),
                "max_memory_mb must be > 0".to_string(),
                "max_file_size_mb must be > 0".to_string(),
                "max_process_count must be >= 1".to_string(),
                "allowed_backends must not be empty".to_string(),
                "warning: network_allowed=true weakens sandbox guarantees".to_string(),
            ]
        );
    }

    #[test]
    fn trust_verdict_order_matches_python_policy_manifest() {
        for (index, verdict) in TRUST_VERDICT_ORDER.iter().enumerate() {
            assert!(trust_verdict_meets_minimum(verdict, verdict).unwrap());
            if index > 0 {
                assert!(trust_verdict_meets_minimum(
                    TRUST_VERDICT_ORDER[index],
                    TRUST_VERDICT_ORDER[index - 1],
                ).unwrap());
            }
            if index + 1 < TRUST_VERDICT_ORDER.len() {
                assert!(!trust_verdict_meets_minimum(
                    TRUST_VERDICT_ORDER[index],
                    TRUST_VERDICT_ORDER[index + 1],
                ).unwrap());
            }
        }
    }

    #[test]
    fn streaming_file_hash_matches_memory() {
        let mut file = tempfile::NamedTempFile::new().unwrap();
        let bytes = vec![0xA5u8; CHUNK_SIZE + 19];
        file.write_all(&bytes).unwrap();
        assert_eq!(sha256_file(file.path().to_str().unwrap()).unwrap(), sha256_bytes(bytes));
    }
}
