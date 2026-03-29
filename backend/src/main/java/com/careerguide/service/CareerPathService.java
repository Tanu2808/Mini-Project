package com.careerguide.service;

import com.careerguide.entity.CareerPath;
import com.careerguide.entity.User;
import com.careerguide.repository.CareerPathRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
@RequiredArgsConstructor
public class CareerPathService {

    private final CareerPathRepository careerPathRepository;
    private final UserService userService;

    public List<CareerPath> getCareerPaths() {
        User user = userService.getCurrentUser();
        if (user.getDomain() != null && !user.getDomain().isBlank()) {
            List<CareerPath> domainPaths = careerPathRepository.findByDomainIgnoreCase(user.getDomain());
            if (!domainPaths.isEmpty()) return domainPaths;
        }
        return careerPathRepository.findAll();
    }

    public CareerPath getCareerPathById(Long id) {
        return careerPathRepository.findById(id)
                .orElseThrow(() -> new RuntimeException("Career path not found: " + id));
    }
}
