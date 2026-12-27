mod runner;
mod scenario;

use anyhow::{Context, Result};
use clap::{Parser, Subcommand};
use std::path::PathBuf;

#[derive(Parser)]
#[command(name = "remnant-runner", version, about = "REMNANT V4 Research phase-controlled experiment runner")]
struct Cli {
    #[command(subcommand)]
    command: Command,
}

#[derive(Subcommand)]
enum Command {
    /// Execute every configured phase and repetition in a scenario.
    Run {
        #[arg(long)]
        scenario: PathBuf,
        #[arg(long)]
        proxy_url: String,
        #[arg(long, default_value = "http://127.0.0.1:8089")]
        origin_control_url: String,
        #[arg(long, env = "REMNANT_CONTROL_TOKEN")]
        control_token: Option<String>,
        #[arg(long, default_value = "./artifacts/run")]
        output_dir: PathBuf,
        #[arg(long, default_value_t = 65)]
        max_concurrency: usize,
    },
    /// Validate a scenario file without contacting an origin or proxy.
    Validate {
        #[arg(long)]
        scenario: PathBuf,
    },
}

#[tokio::main]
async fn main() -> Result<()> {
    let cli = Cli::parse();
    match cli.command {
        Command::Validate { scenario: path } => {
            let scenario = scenario::load(&path)?;
            println!("valid scenario: {} ({})", scenario.scenario_id, scenario.description);
        }
        Command::Run {
            scenario: path,
            proxy_url,
            origin_control_url,
            control_token,
            output_dir,
            max_concurrency,
        } => {
            let scenario = scenario::load(&path)?;
            anyhow::ensure!((1..=65).contains(&max_concurrency), "max-concurrency must be between 1 and 65");
            tokio::fs::create_dir_all(&output_dir).await.context("create output directory")?;
            tokio::fs::copy(&path, output_dir.join("scenario.yaml")).await.context("snapshot scenario")?;
            let summary = runner::execute(
                scenario,
                &proxy_url,
                &origin_control_url,
                control_token.as_deref(),
                &output_dir,
                max_concurrency,
            )
            .await?;
            println!("{}", serde_json::to_string_pretty(&summary)?);
        }
    }
    Ok(())
}
