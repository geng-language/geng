defmodule Ex.MixProject do
  use Mix.Project

  def project,
    do: [app: :ex, version: "0.1.0", elixir: "~> 1.18", releases: [ex: []],
         deps: [{:counter, path: "../lib-counter.otp", manager: :rebar3}]]

  def application, do: [extra_applications: [:logger]]
end
