ExUnit.start()

defmodule Counter do
  use GenServer
  def start_link(_), do: GenServer.start_link(__MODULE__, 0, name: :counter)
  def init(n), do: {:ok, n}
  def handle_call(:incr, _, n), do: {:reply, n + 1, n + 1}
end

defmodule ProbeTest do
  use ExUnit.Case

  test "each test has its own process (a)" do
    IO.puts("test pid #{inspect(self())}")
  end

  test "each test has its own process (b)" do
    IO.puts("test pid #{inspect(self())}")
  end

  test "start_supervised, first" do
    pid = start_supervised!(Counter)
    assert GenServer.call(pid, :incr) == 1
  end

  test "start_supervised, again under the same name" do
    pid = start_supervised!(Counter)
    assert GenServer.call(pid, :incr) == 1
  end

  test "assert_receive with its default timeout" do
    t = System.monotonic_time(:millisecond)
    try do
      assert_receive :never
    rescue
      e -> IO.puts("waited #{System.monotonic_time(:millisecond) - t} ms: #{Exception.message(e) |> String.slice(0, 60)}")
    end
  end

  test "the default test timeout" do
    IO.puts("timeout #{inspect(ExUnit.configuration()[:timeout])}")
  end

  @tag timeout: 2000
  test "a test that hangs" do
    Process.sleep(:infinity)
  end

  test "after the runaway" do
    assert true
  end
end
