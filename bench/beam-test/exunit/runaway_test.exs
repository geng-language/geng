ExUnit.start()
defmodule RunawayTest do
  use ExUnit.Case
  defp overflow(n) when n > 1_000_000_000_000, do: 0
  defp overflow(n), do: 1 + overflow(n + 1)
  test "a runaway recursion" do
    t = System.monotonic_time(:millisecond)
    spawn(fn -> Process.sleep(1000); :ok end)
    IO.puts("start")
    assert overflow(0) == 0
    IO.puts("ended after #{System.monotonic_time(:millisecond) - t}")
  end
  test "after the runaway", do: assert(true)
end
