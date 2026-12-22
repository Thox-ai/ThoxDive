//! ThoxMind answers the shared named questions on the device and adds a
//! calibrated gate to every answer. Requests are text-only and never leave
//! the configured device: no images, no peer hop.
use crate::models::{ModelError, motor::vision::Http, wire::systemone};
use serde_json::{Value, json};

pub(in crate::models) async fn send(
    http: &Http,
    mut state: Value,
    images: Vec<String>,
) -> Result<Value, ModelError> {
    // The engine scores text. Answering a visual question from text alone
    // would look like evidence, so refuse instead of dropping the frames.
    if !images.is_empty() {
        return Err(ModelError::Config(
            "ThoxMind decisions are text-only".into(),
        ));
    }
    let named = systemone::named(&mut state)?;
    let mut body = json!({
        "state":state,
        "questions":named,
        "escalate":"never",
        "constraints":{"locality":"device_only"}
    });
    if let Some(model) = http.model.as_deref().filter(|m| !m.trim().is_empty()) {
        body["model"] = json!(model);
    }
    http.post("/thoxmind", body).await
}

/// An answer counts only when its gate passed on the device that was asked.
/// `escalate` and `abstain` mean the distribution did not clear that device's
/// thresholds. A reply placed anywhere but `local` broke the request's
/// `device_only` constraint and is not trusted.
pub(in crate::models) fn cleared(reply: &Value, name: &str) -> bool {
    reply["answers"][name]["gate"]["verdict"] == "pass"
        && reply["decided_by"]["placement"] == "local"
}
