.PHONY: release clean

SKILL_FILE = release/vfr-flight-plan.skill

release: clean
	@echo "📦 Packaging vfr-flight-plan.skill..."
	@cd . && zip -r $(SKILL_FILE) \
		SKILL.md \
		scripts/ \
		references/ \
		assets/Flight-Plan-Form-2004.pdf \
		-x "assets/sample-output.png"
	@echo "✅ $(SKILL_FILE) ($$(du -h $(SKILL_FILE) | cut -f1))"

clean:
	@rm -f $(SKILL_FILE)
