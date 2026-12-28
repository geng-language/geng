import jenkins.model.Jenkins
Thread.start { try { def j = Jenkins.get(); while (j.initLevel != hudson.init.InitMilestone.COMPLETED) sleep(100)
 println "PROBE plugin=" + j.pluginManager.getPlugin("geng-hello")?.version + " active=" + j.pluginManager.getPlugin("geng-hello")?.active
 def c = j.pluginManager.uberClassLoader.loadClass("geng.hello.GreetBuilder")
 def p = j.createProject(hudson.model.FreeStyleProject, "hello"); p.buildersList.add(c.getConstructor(String).newInstance("Jenkins")); p.save()
 println "PROBE saved " + (p.configFile.asString() =~ /(?s)<builders>.*<\/builders>/)[0].replaceAll(/\s+/, " ")
 p.doReload(); println "PROBE reloaded who=" + p.buildersList[0].who
 def b = p.scheduleBuild2(0).get(); println "PROBE result=" + b.result; b.getLog(20).each { println "PROBE log| " + it } } catch (Throwable t) { println "PROBE FAILED " + t; t.printStackTrace() } finally { println "PROBE done" } }
