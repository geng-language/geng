defmodule Ex do
  # A Geng server started from Elixir, called twice.
  def count do
    {:ok, p} = :geng_server.start_link(:"app@Counter", %{})
    {GenServer.call(p, :count), GenServer.call(p, :count)}
  end
end
