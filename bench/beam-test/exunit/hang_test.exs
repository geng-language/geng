ExUnit.start(timeout: 1000)
defmodule HangTest do
  use ExUnit.Case
  test "hangs" do
    Process.sleep(:infinity)
  end
end
