# The Elixir side of m2-beam-toptier.md §TT10's benchmark: each workload as an
# Elixir program would write it.
defmodule BenchEx do
  use GenServer

  def fib(n) when n < 2, do: n
  def fib(n), do: fib(n - 1) + fib(n - 2)

  def map_sum(n), do: fill(1, n, %{}) |> Enum.reduce(0, fn {_, v}, s -> s + v end)

  defp fill(i, n, m) when i > n, do: m
  defp fill(i, n, m), do: fill(i + 1, n, Map.put(m, i, rem(i, 1000)))

  def word_count(text) do
    text
    |> String.split(" ")
    |> Enum.reduce(%{}, fn w, m -> Map.update(m, w, 1, &(&1 + 1)) end)
    |> map_size()
  end

  def server_calls(n) do
    {:ok, p} = GenServer.start(__MODULE__, 0)
    final = calls(p, n)
    GenServer.stop(p)
    final
  end

  defp calls(p, 0), do: GenServer.call(p, :get)
  defp calls(p, n) do
    GenServer.call(p, :add)
    calls(p, n - 1)
  end

  @impl true
  def init(c), do: {:ok, c}

  @impl true
  def handle_call(:add, _, c), do: {:reply, :ok, c + 1}
  def handle_call(:get, _, c), do: {:reply, c, c}
end
